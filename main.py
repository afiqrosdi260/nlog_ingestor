"""
NLOG Ingestion Orchestrator
Runs all three modules in sequence:
  A → Bulk downloader (static files)
  B → Playwright datacenter scraper
  C → REST API client

Usage:
  python main.py                  # Run everything
  python main.py --modules a      # Only bulk download
  python main.py --modules a b    # Bulk + scraper
  python main.py --modules c      # Only API
  python main.py --no-headless    # Show browser (debug)
"""

import sys
import argparse
from pathlib import Path
from loguru import logger

# Configure logger
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    level="INFO",
)
logger.add(
    Path(__file__).parent / "data" / "ingestor.log",
    rotation="10 MB",
    level="DEBUG",
)


def run_module_a(delay: float = 1.5):
    """Module A: Bulk file downloader."""
    print("\n" + "="*60)
    print("MODULE A: BULK FILE DOWNLOADER")
    print("="*60)
    print(f"Downloading {len(__import__('config').BULK_FILES)} files...")
    from downloaders.bulk_downloader import run_bulk_download
    results = run_bulk_download(delay=delay)
    print(f"\nResult: {len(results['success'])} success, {len(results['failed'])} failed")
    return results


def run_module_b(headless: bool = True):
    """Module B: Playwright datacenter scraper."""
    print("\n" + "="*60)
    print("MODULE B: DATACENTER PLAYWRIGHT SCRAPER")
    print("="*60)
    from scrapers.datacenter_scraper import NLOGDatacenterScraper
    scraper = NLOGDatacenterScraper(headless=headless)

    print("\n[B.1] Discovering REST endpoints via XHR interception...")
    endpoints = scraper.discover_all_api_endpoints()
    print(f"Found {len(endpoints)} unique endpoints")

    print("\n[B.2] Scraping borehole overview...")
    path = scraper.scrape_borehole_overview()
    print(f"Borehole data: {path}")

    print("\n[B.3] Scraping production data...")
    path = scraper.scrape_production_data()
    print(f"Production data: {path}")

    return endpoints


def run_module_d():
    """Module D: Load all scraped data into PostgreSQL."""
    print("\n" + "="*60)
    print("MODULE D: POSTGRESQL LOADER")
    print("="*60)
    from db.loader import run_loader
    run_loader()


def run_module_c():
    """Module C: REST API client."""
    print("\n" + "="*60)
    print("MODULE C: REST API CLIENT")
    print("="*60)
    from api.rest_client import NLOGRestClient
    client = NLOGRestClient()
    client.run()


def main():
    parser = argparse.ArgumentParser(
        description="NLOG Complete Data Ingestion Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Modules:
  a  Bulk downloader    - 60+ static files (ZIP, XLSX, PDF)
  b  Datacenter scraper - Playwright-based JS app scraping
  c  REST API client    - brh-web API calls with session

Examples:
  python main.py                   Run all three modules
  python main.py --modules a       Only download static files
  python main.py --modules a b     Download + scrape datacenter
  python main.py --modules b c     Scrape + call API
  python main.py --no-headless     Show browser for debugging
  python main.py --delay 2.0       Slower requests (polite mode)
        """,
    )
    parser.add_argument(
        "--modules",
        nargs="+",
        choices=["a", "b", "c", "d"],
        default=["a", "b", "c"],
        help="Which modules to run (default: all)",
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Show browser window (useful for debugging)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.5,
        help="Delay between requests in seconds (default: 1.5)",
    )
    args = parser.parse_args()

    print("\n" + "="*60)
    print("NLOG COMPLETE DATA INGESTION PIPELINE")
    print("="*60)
    print(f"Modules: {', '.join(args.modules).upper()}")
    print(f"Headless: {not args.no_headless}")
    print(f"Delay: {args.delay}s")
    print(f"Output: {Path(__file__).parent / 'data' / 'raw'}")

    if "a" in args.modules:
        run_module_a(delay=args.delay)

    if "b" in args.modules:
        run_module_b(headless=not args.no_headless)

    if "c" in args.modules:
        run_module_c()

    if "d" in args.modules:
        run_module_d()

    print("\n" + "="*60)
    print("PIPELINE COMPLETE")
    print("="*60)
    print(f"\nData saved to: {Path(__file__).parent / 'data' / 'raw'}")
    print("\nDirectory structure:")
    raw = Path(__file__).parent / "data" / "raw"
    if raw.exists():
        for p in sorted(raw.rglob("*")):
            if p.is_file():
                size = p.stat().st_size
                print(f"  {p.relative_to(raw)} ({size/1024:.1f} KB)")


if __name__ == "__main__":
    main()
