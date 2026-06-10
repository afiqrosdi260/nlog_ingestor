# NLOG Complete Data Ingestion Pipeline

Full data extraction from https://www.nlog.nl — Dutch subsurface portal
for oil, gas, geothermal, and subsurface data.

Managed by TNO (Geological Survey of the Netherlands) on behalf of the
Dutch Ministry of Economic Affairs and Climate Policy.

---

## What This Ingests

### Module A — Bulk Direct Downloads (60+ files)
| Category | Contents |
|---|---|
| Borehole thematic data | Deviation surveys, gas compositions, porosity/permeability, Rock-Eval, stratigraphy, vitrinite reflectance |
| Field annual reports | Art. 113 Mining Decree data, 2003–2016 |
| Structural maps | 2003–2006 per-field structural maps (ZIP) |
| Reservoir property grids | Porosity + permeability for 17 formations (ARC + ZMAP format) |
| Petrophysical data | Analysis spreadsheets, log playbacks, poro-perm plots |
| PDFs | Rock-Eval explanation, vitrinite explanation, seismic fees |

### Module B — Playwright Datacenter Scraper
| Target | Contents |
|---|---|
| Borehole overview | All wells/boreholes with admin data (table export or pagination) |
| Production & injection | Per-well/field/licence volumes from 2003 onwards |
| XHR interception | Discovers all live REST API endpoints used by the JS app |

### Module C — REST API Client
| Endpoint | Contents |
|---|---|
| `/brh-web/rest/brh/currentlydrilling` | Currently active drilling wells |
| + dynamically discovered endpoints | All XHR calls intercepted by Module B |

---

## Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browser (Chromium only, ~150MB)
playwright install chromium
```

---

## Usage

```bash
# Run everything (recommended first time)
python main.py

# Module A only: download all static files (~few GB)
python main.py --modules a

# Module B only: scrape Datacenter JS app
python main.py --modules b

# Module C only: call REST API
python main.py --modules c

# Debug mode: show browser window
python main.py --modules b c --no-headless

# Polite mode: slower requests
python main.py --delay 3.0
```

---

## Output Structure

```
data/
└── raw/
    ├── thematic_boreholes/
    │   └── thematische_data_boringen.zip
    │   └── thematische_data_boringen/    # extracted
    │       ├── deviation_surveys.xlsx
    │       ├── gas_compositions.xlsx
    │       ├── porosity_permeability.xlsx
    │       ├── rock_eval.xlsx
    │       ├── stratigraphy.xlsx
    │       └── vitrinite_reflectance.xlsx
    ├── annual_report_2016/
    │   └── release_annual_report_2016.xlsx
    ├── ... (one folder per key)
    ├── reservoir_*/
    │   └── *.zip  (ARC/ZMAP grids)
    ├── boreholes/
    │   └── borehole_overview.csv        # from Playwright
    ├── production/
    │   └── production_well.csv          # from Playwright
    └── api/
        ├── currently_drilling.json      # from REST API
        ├── intercepted_endpoints.json   # discovered endpoints
        └── disc_*.json                  # dynamically discovered data
```

---

## Notes on Each Module

### Module A
- Fully automatable, no browser needed
- ~60 files, estimated total size: 500MB–2GB depending on seismic grids
- Files that already exist are skipped (resume-safe)
- Retry logic: 3 attempts with exponential backoff

### Module B
- Uses Chromium via Playwright (real browser, bypasses JS rendering)
- **XHR interception** is the key feature: discovers all REST endpoints
  used by the datacenter app → feeds Module C
- If the datacenter has an export button, it clicks it and saves the file
- Falls back to table pagination if no export button
- Saves raw HTML source if no table found (inspect and update selectors)

### Module C  
- The `brh-web/rest` API is **CORS-restricted** — requires browser session
- Module C first opens a real browser to get session cookies, then calls
  the API with those cookies via httpx
- Falls back to calling endpoints directly from within the browser context
  (same-origin, bypasses CORS entirely)
- All JSON responses saved to `data/raw/api/`

---

## Key Findings from Site Exploration

1. **The REST API (`/brh-web/rest/brh/*`) returns 403 from non-browser clients**
   — it checks `Referer` and may use CSRF tokens. Module C handles this.

2. **Production data (2003+)** is only accessible via the Datacenter JS app.
   No direct download URL exists for the full dataset.

3. **Seismic data** (2D/3D lines) can be downloaded via the interactive map
   or requested via email for pre-stack/multi-client data.

4. **Per-well logs (LIS/LAS)** require navigating to individual borehole pages
   in the Datacenter. These are not bulk-downloadable without scraping each page.

---

## Extending for Per-Well LAS/LIS Download

To get actual well logs (LAS/LIS files), extend Module B:

```python
# In datacenter_scraper.py, add:
def scrape_per_well_logs(self, well_names: list[str]):
    """
    For each well, navigate to its datacenter page,
    find the Logs tab, and download LIS/LAS files.
    """
    for well in well_names:
        url = f"{BASE_URL}/datacenter/brh/{well}?lang=en"
        # Navigate, find logs tab, download files
        ...
```
