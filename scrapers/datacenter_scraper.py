"""
Module B: Datacenter Playwright Scraper
Scrapes the NLOG Datacenter JS app for:
  1. Full borehole/well list with all admin data
  2. Production & injection data per well/field/licence

The Datacenter is a React/Angular SPA — requires real browser execution.
Also intercepts XHR calls to capture REST API endpoints (feeds Module C).
"""

import json
import time
import csv
from pathlib import Path
from typing import Optional
from datetime import datetime

import sys
from loguru import logger

try:
    from playwright.sync_api import sync_playwright, Page, BrowserContext, Request, Response
except ImportError:
    raise ImportError("Run: pip install playwright && playwright install chromium")

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import BASE_URL

OUT_DIR = Path(__file__).parent.parent / "data" / "raw"
API_LOG_FILE = Path(__file__).parent.parent / "data" / "discovered_api_endpoints.json"


class NLOGDatacenterScraper:
    """
    Playwright-based scraper for NLOG Datacenter.

    Dual purpose:
    1. Scrapes visible table data (borehole list, production data)
    2. Intercepts all XHR/fetch calls to discover live REST endpoints
    """

    def __init__(self, headless: bool = True, slow_mo: int = 200):
        self.headless = headless
        self.slow_mo = slow_mo
        self.discovered_endpoints: list[dict] = []
        self.out_dir = OUT_DIR
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def _setup_interceptors(self, page: Page):
        """Intercept all network requests to discover API endpoints."""

        def on_request(request: Request):
            url = request.url
            # Capture all XHR/fetch calls (REST API calls)
            if request.resource_type in ("xhr", "fetch"):
                entry = {
                    "url": url,
                    "method": request.method,
                    "resource_type": request.resource_type,
                    "headers": dict(request.headers),
                    "timestamp": datetime.utcnow().isoformat(),
                }
                self.discovered_endpoints.append(entry)
                logger.debug(f"[XHR] {request.method} {url}")

        def on_response(response: Response):
            url = response.url
            # Log successful API responses
            if response.request.resource_type in ("xhr", "fetch") and response.status == 200:
                ct = response.headers.get("content-type", "")
                for entry in self.discovered_endpoints:
                    if entry["url"] == url:
                        entry["response_status"] = response.status
                        entry["response_content_type"] = ct
                        break

        page.on("request", on_request)
        page.on("response", on_response)

    def _save_discovered_endpoints(self):
        """Save all discovered API endpoints to file."""
        API_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

        # Deduplicate by URL
        seen = set()
        unique = []
        for ep in self.discovered_endpoints:
            if ep["url"] not in seen:
                seen.add(ep["url"])
                unique.append(ep)

        API_LOG_FILE.write_text(json.dumps(unique, indent=2))
        logger.success(f"Saved {len(unique)} discovered endpoints → {API_LOG_FILE}")

        # Print summary
        print("\n=== DISCOVERED REST API ENDPOINTS ===")
        for ep in unique:
            print(f"  {ep['method']} {ep['url']}")
        print()

    def scrape_borehole_overview(self) -> Optional[Path]:
        """
        Scrape the full borehole/well overview table.
        URL: /datacenter/brh-overview?lang=en

        Returns path to saved CSV.
        """
        out_file = self.out_dir / "boreholes" / "borehole_overview.csv"
        out_file.parent.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"
                ),
                locale="en-US",
            )
            page = context.new_page()
            self._setup_interceptors(page)

            logger.info("Navigating to borehole overview...")
            page.goto(f"{BASE_URL}/datacenter/brh-overview?lang=en", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(3000)

            # Try to find and interact with the data table
            all_rows = []

            # Strategy 1: Direct table extraction
            table = page.query_selector("table")
            if table:
                logger.info("Found table element, extracting...")
                rows = page.query_selector_all("table tr")
                for row in rows:
                    cells = row.query_selector_all("td, th")
                    row_data = [cell.inner_text().strip() for cell in cells]
                    if any(row_data):
                        all_rows.append(row_data)
                logger.info(f"Extracted {len(all_rows)} rows from table")

            # Strategy 2: Look for export/download button
            export_buttons = page.query_selector_all(
                "button:has-text('Export'), button:has-text('Download'), "
                "a:has-text('CSV'), a:has-text('Excel'), a:has-text('xlsx')"
            )
            if export_buttons:
                logger.info(f"Found {len(export_buttons)} export button(s), clicking first...")
                with page.expect_download(timeout=30000) as download_info:
                    export_buttons[0].click()
                download = download_info.value
                download_path = out_file.parent / download.suggested_filename
                download.save_as(download_path)
                logger.success(f"Downloaded file via export button: {download_path}")
                self._save_discovered_endpoints()
                browser.close()
                return download_path

            # Strategy 3: Paginate through all pages
            if all_rows:
                page_num = 1
                while True:
                    next_btn = page.query_selector(
                        "button:has-text('Next'), a:has-text('Next'), "
                        "[aria-label='Next page'], .pagination-next:not(.disabled)"
                    )
                    if not next_btn:
                        break
                    logger.info(f"Clicking next page (page {page_num + 1})...")
                    next_btn.click()
                    page.wait_for_timeout(2000)
                    page.wait_for_load_state("networkidle")

                    rows = page.query_selector_all("table tr")
                    new_rows = []
                    for row in rows[1:]:  # skip header
                        cells = row.query_selector_all("td")
                        row_data = [cell.inner_text().strip() for cell in cells]
                        if any(row_data):
                            new_rows.append(row_data)

                    if not new_rows:
                        break
                    all_rows.extend(new_rows)
                    page_num += 1

            # Save whatever we have
            if all_rows:
                with open(out_file, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerows(all_rows)
                logger.success(f"Saved {len(all_rows)} rows → {out_file}")
            else:
                # Save page source for manual inspection
                source_file = out_file.parent / "borehole_overview_source.html"
                source_file.write_text(page.content())
                logger.warning(f"No table found. Saved page source → {source_file}")
                logger.info("Inspect the HTML to find the correct selectors.")

            self._save_discovered_endpoints()
            browser.close()
            return out_file if out_file.exists() else None

    def scrape_production_data(
        self,
        filter_type: str = "well",  # "well" | "field" | "licence"
        max_items: int = 0,         # 0 = all
    ) -> Optional[Path]:
        """
        Scrape production & injection data from the Datacenter.

        Strategy:
        1. Navigate to datacenter
        2. Select data type filter
        3. Export or paginate-scrape all records
        4. Intercept API calls for programmatic access

        Args:
            filter_type: Level to query (well/field/licence)
            max_items: Max items to scrape (0 = unlimited)
        """
        out_file = self.out_dir / "production" / f"production_{filter_type}.csv"
        out_file.parent.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
            context = browser.new_context(locale="en-US")
            page = context.new_page()
            self._setup_interceptors(page)

            logger.info(f"Navigating to datacenter (production, type={filter_type})...")
            page.goto(f"{BASE_URL}/datacenter/?lang=en", wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(3000)

            # Try to find production data section
            prod_links = page.query_selector_all(
                "a:has-text('Production'), a:has-text('Productie'), "
                "button:has-text('Production')"
            )
            if prod_links:
                logger.info("Found production section link, clicking...")
                prod_links[0].click()
                page.wait_for_timeout(2000)

            # Look for filter/dropdown for well/field/licence
            selects = page.query_selector_all("select")
            for sel in selects:
                options = sel.query_selector_all("option")
                opt_texts = [o.inner_text() for o in options]
                logger.debug(f"Select options: {opt_texts}")

            # Try export
            export_btns = page.query_selector_all(
                "button:has-text('Export'), button:has-text('Download'), "
                "a:has-text('CSV'), a:has-text('Excel')"
            )
            if export_btns:
                logger.info("Found export button, attempting download...")
                try:
                    with page.expect_download(timeout=60000) as dl_info:
                        export_btns[0].click()
                    dl = dl_info.value
                    save_path = out_file.parent / dl.suggested_filename
                    dl.save_as(save_path)
                    logger.success(f"Downloaded: {save_path}")
                    self._save_discovered_endpoints()
                    browser.close()
                    return save_path
                except Exception as e:
                    logger.warning(f"Export button click failed: {e}")

            # Save page source + all intercepted endpoints for analysis
            source_file = out_file.parent / "datacenter_production_source.html"
            source_file.write_text(page.content())
            logger.info(f"Page source saved → {source_file}")

            self._save_discovered_endpoints()
            browser.close()
            return None

    def discover_all_api_endpoints(self) -> list[dict]:
        """
        Navigate through all major Datacenter pages while intercepting XHR.
        This reveals all live REST API endpoints used by the JS app.
        """
        pages_to_visit = [
            f"{BASE_URL}/datacenter/?lang=en",
            f"{BASE_URL}/datacenter/brh-overview?lang=en",
            f"{BASE_URL}/nlog-mapviewer?lang=en",
        ]

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless, slow_mo=300)
            context = browser.new_context(locale="en-US")
            page = context.new_page()
            self._setup_interceptors(page)

            for url in pages_to_visit:
                logger.info(f"Visiting: {url}")
                try:
                    page.goto(url, wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(4000)

                    # Trigger interactions that cause API calls
                    # Click around to trigger data loading
                    clickable = page.query_selector_all("button, a, select")
                    for el in clickable[:5]:
                        try:
                            el.click(timeout=1000)
                            page.wait_for_timeout(1000)
                        except Exception:
                            pass
                except Exception as e:
                    logger.warning(f"Error visiting {url}: {e}")

            browser.close()

        self._save_discovered_endpoints()
        return self.discovered_endpoints


def run_datacenter_scraper(headless: bool = True):
    """Run full datacenter scraping pipeline."""
    scraper = NLOGDatacenterScraper(headless=headless)

    print("\n" + "="*60)
    print("STEP 1: Discover REST API endpoints via XHR interception")
    print("="*60)
    endpoints = scraper.discover_all_api_endpoints()
    print(f"\nFound {len(endpoints)} unique API endpoints")

    print("\n" + "="*60)
    print("STEP 2: Scrape borehole overview")
    print("="*60)
    path = scraper.scrape_borehole_overview()
    print(f"Result: {path}")

    print("\n" + "="*60)
    print("STEP 3: Scrape production data")
    print("="*60)
    path = scraper.scrape_production_data()
    print(f"Result: {path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NLOG Datacenter Playwright Scraper")
    parser.add_argument("--no-headless", action="store_true", help="Show browser window")
    parser.add_argument(
        "--mode",
        choices=["all", "discover", "boreholes", "production"],
        default="all",
        help="What to scrape",
    )
    args = parser.parse_args()

    scraper = NLOGDatacenterScraper(headless=not args.no_headless)

    if args.mode in ("all", "discover"):
        scraper.discover_all_api_endpoints()

    if args.mode in ("all", "boreholes"):
        scraper.scrape_borehole_overview()

    if args.mode in ("all", "production"):
        scraper.scrape_production_data()
