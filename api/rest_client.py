"""
Module C: REST API Client
Calls NLOG REST endpoints discovered by the Playwright scraper.

The brh-web REST API requires a valid browser session (cookies + Referer).
Two modes:
  1. Session-based: extracts cookies from Playwright, then uses httpx
  2. Playwright-native: makes API calls directly inside the browser context

Key known endpoint:
  GET /brh-web/rest/brh/currentlydrilling?lang=en

Additional endpoints discovered dynamically by the datacenter scraper
and stored in data/discovered_api_endpoints.json
"""

import json
import time
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

import httpx
from loguru import logger

try:
    from playwright.sync_api import sync_playwright, BrowserContext
except ImportError:
    raise ImportError("Run: pip install playwright && playwright install chromium")

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import BASE_URL, HEADERS, REST_ENDPOINTS

OUT_DIR = Path(__file__).parent.parent / "data" / "raw" / "api"
API_LOG_FILE = Path(__file__).parent.parent / "data" / "discovered_api_endpoints.json"


class NLOGRestClient:
    """
    REST API client for NLOG brh-web endpoints.
    
    Uses Playwright to establish a valid browser session, then extracts
    cookies and calls the REST API endpoints directly with httpx.
    """

    def __init__(self):
        self.session_cookies: dict = {}
        self.session_headers: dict = {}
        self.out_dir = OUT_DIR
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.discovered_endpoints: list[dict] = []

    def _load_discovered_endpoints(self) -> list[dict]:
        """Load endpoints discovered by the Playwright scraper."""
        if API_LOG_FILE.exists():
            data = json.loads(API_LOG_FILE.read_text())
            logger.info(f"Loaded {len(data)} previously discovered endpoints")
            return data
        return []

    def _establish_session_via_playwright(self) -> dict:
        """
        Open the NLOG datacenter in a real browser to get valid session cookies,
        then return the cookies for use in httpx.
        """
        logger.info("Establishing browser session via Playwright...")
        
        cookies = {}
        intercepted = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(locale="en-US")
            page = context.new_page()

            # Intercept REST calls while loading
            def on_request(req):
                if "brh-web/rest" in req.url:
                    intercepted.append({
                        "url": req.url,
                        "method": req.method,
                        "headers": dict(req.headers),
                    })

            page.on("request", on_request)

            # Load the datacenter to trigger session setup
            page.goto(f"{BASE_URL}/datacenter/?lang=en", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(3000)

            # Load borehole overview to trigger more API calls
            page.goto(f"{BASE_URL}/datacenter/brh-overview?lang=en", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(3000)

            # Extract cookies
            browser_cookies = context.cookies()
            cookies = {c["name"]: c["value"] for c in browser_cookies}
            logger.info(f"Extracted {len(cookies)} cookies: {list(cookies.keys())}")

            # Try calling REST API directly from the browser context (same-origin, no CORS issue)
            logger.info("Attempting REST calls from within browser context...")
            
            results = {}
            for name, endpoint in REST_ENDPOINTS.items():
                try:
                    js_result = page.evaluate(f"""
                        async () => {{
                            const resp = await fetch('{BASE_URL}{endpoint}', {{
                                headers: {{
                                    'Accept': 'application/json',
                                    'X-Requested-With': 'XMLHttpRequest'
                                }}
                            }});
                            return {{
                                status: resp.status,
                                contentType: resp.headers.get('content-type'),
                                body: await resp.text()
                            }};
                        }}
                    """)
                    results[name] = js_result
                    status = js_result.get("status")
                    logger.info(f"  {name}: HTTP {status}")
                    if status == 200:
                        body = js_result.get("body", "")
                        logger.success(f"  ✅ Got data ({len(body)} bytes)")
                        # Save to file
                        out_file = self.out_dir / f"{name}.json"
                        try:
                            parsed = json.loads(body)
                            out_file.write_text(json.dumps(parsed, indent=2))
                        except Exception:
                            out_file.write_text(body)
                        logger.success(f"  Saved → {out_file}")
                except Exception as e:
                    logger.warning(f"  {name}: {e}")

            # Also try intercepted endpoints
            for ep_info in intercepted:
                ep_url = ep_info["url"]
                ep_name = ep_url.split("/brh/")[-1].split("?")[0].replace("/", "_")
                if ep_name not in results:
                    try:
                        js_result = page.evaluate(f"""
                            async () => {{
                                const resp = await fetch('{ep_url}', {{
                                    headers: {{ 'Accept': 'application/json' }}
                                }});
                                return {{
                                    status: resp.status,
                                    body: await resp.text()
                                }};
                            }}
                        """)
                        if js_result.get("status") == 200:
                            body = js_result.get("body", "")
                            out_file = self.out_dir / f"discovered_{ep_name}.json"
                            try:
                                parsed = json.loads(body)
                                out_file.write_text(json.dumps(parsed, indent=2))
                            except Exception:
                                out_file.write_text(body)
                            logger.success(f"  ✅ {ep_name} saved → {out_file}")
                    except Exception:
                        pass

            # Save all intercepted endpoints
            if intercepted:
                intercepted_file = self.out_dir / "intercepted_endpoints.json"
                intercepted_file.write_text(json.dumps(intercepted, indent=2))
                logger.info(f"Intercepted {len(intercepted)} REST calls → {intercepted_file}")
                print("\n=== INTERCEPTED REST ENDPOINTS ===")
                for ep in intercepted:
                    print(f"  {ep['method']} {ep['url']}")

            self.session_cookies = cookies
            self.discovered_endpoints = intercepted
            browser.close()

        return cookies

    def call_endpoint(
        self,
        endpoint: str,
        params: Optional[dict] = None,
        save_as: Optional[str] = None,
    ) -> Optional[Any]:
        """
        Call a REST endpoint using the established session.
        Falls back to browser-based call if httpx fails.
        """
        url = BASE_URL + endpoint
        headers = {
            **HEADERS,
            "Referer": f"{BASE_URL}/datacenter/",
            "X-Requested-With": "XMLHttpRequest",
        }

        try:
            with httpx.Client(
                cookies=self.session_cookies,
                headers=headers,
                follow_redirects=True,
                timeout=30,
            ) as client:
                r = client.get(url, params=params)
                logger.info(f"GET {url} → HTTP {r.status_code}")

                if r.status_code == 200:
                    ct = r.headers.get("content-type", "")
                    if "json" in ct:
                        data = r.json()
                    else:
                        data = r.text

                    if save_as:
                        out_file = self.out_dir / save_as
                        if isinstance(data, (dict, list)):
                            out_file.write_text(json.dumps(data, indent=2))
                        else:
                            out_file.write_text(str(data))
                        logger.success(f"Saved → {out_file}")

                    return data
                else:
                    logger.warning(f"HTTP {r.status_code} for {url}")
                    return None

        except Exception as e:
            logger.error(f"Request failed: {e}")
            return None

    def run(self):
        """Full API discovery and data pull pipeline."""
        print("\n" + "="*60)
        print("MODULE C: REST API CLIENT")
        print("="*60)

        # Step 1: Establish session
        self._establish_session_via_playwright()

        # Step 2: Load previously discovered endpoints
        discovered = self._load_discovered_endpoints()

        # Step 3: Call known endpoints
        print("\n--- Calling known endpoints ---")
        for name, endpoint in REST_ENDPOINTS.items():
            data = self.call_endpoint(endpoint, save_as=f"{name}.json")
            if data:
                count = len(data) if isinstance(data, list) else "N/A"
                print(f"  ✅ {name}: {count} records")
            else:
                print(f"  ❌ {name}: no data")

        # Step 4: Call all discovered endpoints
        if discovered:
            print(f"\n--- Calling {len(discovered)} discovered endpoints ---")
            for ep in discovered:
                ep_url = ep["url"]
                ep_path = ep_url.replace(BASE_URL, "")
                ep_name = ep_path.split("/brh/")[-1].split("?")[0].replace("/", "_")
                data = self.call_endpoint(ep_path, save_as=f"disc_{ep_name}.json")
                if data:
                    count = len(data) if isinstance(data, list) else "N/A"
                    print(f"  ✅ {ep_name}: {count} records")

        print(f"\nAll API data saved to: {self.out_dir}")


if __name__ == "__main__":
    client = NLOGRestClient()
    client.run()
