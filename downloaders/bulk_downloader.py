"""
Module A: Bulk Direct Downloader
Downloads all static files from NLOG: ZIPs, XLSXs, PDFs.
No JS required. Run this first.
"""

import zipfile
import io
import time
import sys
from pathlib import Path
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from tqdm import tqdm
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import BASE_URL, HEADERS, BULK_FILES

# Output directory
OUT_DIR = Path(__file__).parent.parent / "data" / "raw"


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=2, max=30),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
)
def download_file(
    client: httpx.Client,
    key: str,
    url_path: str,
    out_dir: Path,
    extract_zip: bool = True,
) -> Optional[Path]:
    """Download a single file, with retry logic."""
    full_url = BASE_URL + url_path
    filename = url_path.split("/")[-1].split("?")[0]
    dest = out_dir / key / filename

    if dest.exists():
        logger.info(f"[SKIP] {key} already downloaded: {dest}")
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"[GET] {key}: {full_url}")
    try:
        with client.stream("GET", full_url, timeout=120) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0))
            content = b""
            with tqdm(
                total=total or None,
                unit="B",
                unit_scale=True,
                desc=filename[:40],
                leave=False,
            ) as pbar:
                for chunk in r.iter_bytes(chunk_size=65536):
                    content += chunk
                    pbar.update(len(chunk))

        dest.write_bytes(content)
        logger.success(f"[DONE] {key} → {dest} ({len(content)/1024:.1f} KB)")

        # Auto-extract ZIPs
        if extract_zip and filename.endswith(".zip"):
            extract_dir = dest.parent / filename.replace(".zip", "")
            extract_dir.mkdir(exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                zf.extractall(extract_dir)
            logger.info(f"[UNZIP] Extracted to {extract_dir}")

        return dest

    except httpx.HTTPStatusError as e:
        logger.error(f"[FAIL] {key}: HTTP {e.response.status_code} for {full_url}")
        return None


def run_bulk_download(
    keys: Optional[list] = None,
    extract_zips: bool = True,
    delay: float = 1.5,
) -> dict:
    """
    Download all (or selected) bulk files from NLOG.

    Args:
        keys: List of keys from BULK_FILES to download. None = all.
        extract_zips: Auto-extract ZIP files after download.
        delay: Seconds between requests (be polite to the server).

    Returns:
        dict with success/failure counts and paths.
    """
    targets = {k: v for k, v in BULK_FILES.items() if keys is None or k in keys}
    total = len(targets)
    results = {"success": [], "failed": [], "skipped": []}

    logger.info(f"Starting bulk download: {total} files → {OUT_DIR}")

    with httpx.Client(
        headers=HEADERS,
        follow_redirects=True,
        timeout=120,
    ) as client:
        for i, (key, meta) in enumerate(targets.items(), 1):
            logger.info(f"[{i}/{total}] {key}: {meta['desc']}")
            path = download_file(
                client,
                key=key,
                url_path=meta["url"],
                out_dir=OUT_DIR,
                extract_zip=extract_zips,
            )
            if path:
                results["success"].append(key)
            else:
                results["failed"].append(key)

            if i < total:
                time.sleep(delay)

    logger.info(
        f"\n{'='*50}\n"
        f"Bulk download complete:\n"
        f"  ✅ Success: {len(results['success'])}\n"
        f"  ❌ Failed:  {len(results['failed'])}\n"
        f"  ⏭️  Skipped: {len(results['skipped'])}\n"
    )
    if results["failed"]:
        logger.warning(f"Failed: {results['failed']}")

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NLOG Bulk File Downloader")
    parser.add_argument("--keys", nargs="*", help="Specific keys to download (default: all)")
    parser.add_argument("--no-extract", action="store_true", help="Don't extract ZIPs")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between requests (default: 1.5s)")
    args = parser.parse_args()

    run_bulk_download(
        keys=args.keys,
        extract_zips=not args.no_extract,
        delay=args.delay,
    )
