"""
NLOG Ingestion Config
All known URLs and endpoints catalogued from site exploration.
"""

BASE_URL = "https://www.nlog.nl"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nlog.nl/",
}

# ─────────────────────────────────────────────
# A. BULK DIRECT DOWNLOADS (httpx, no JS needed)
# ─────────────────────────────────────────────

BULK_FILES = {
    # --- Borehole thematic data (all wells, one ZIP) ---
    "thematic_boreholes": {
        "url": "/sites/default/files/2026-04/thematische_data_boringen.zip",
        "desc": "All borehole thematic data: deviation, gas, porosity, rock-eval, stratigraphy, vitrinite",
        "format": "zip",
    },

    # --- Field annual reports (art. 113) ---
    "annual_report_2016": {
        "url": "/sites/default/files/2026-02/release_annual_report_2016.xlsx",
        "desc": "Field annual report 2016 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2015": {
        "url": "/sites/default/files/2026-02/release_annual_report_2015.xlsx",
        "desc": "Field annual report 2015 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2014": {
        "url": "/sites/default/files/2024-03/release_annual_report_2014.xlsx",
        "desc": "Field annual report 2014 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2013": {
        "url": "/sites/default/files/2023-02/release_annual_report_2013.xlsx",
        "desc": "Field annual report 2013 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2012": {
        "url": "/sites/default/files/2022-03/release_annual_report_2012.xlsx",
        "desc": "Field annual report 2012 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2011": {
        "url": "/sites/default/files/2021-03/release_annual_report_2011.xlsx",
        "desc": "Field annual report 2011 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2010": {
        "url": "/sites/default/files/2020-02/release_annual_report_2010.xlsx",
        "desc": "Field annual report 2010 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2009": {
        "url": "/sites/default/files/2019-03/Release_Annual_Report_2009_1.xlsx",
        "desc": "Field annual report 2009 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2008": {
        "url": "/sites/default/files/release_annual_report_2008.xlsx",
        "desc": "Field annual report 2008 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2007": {
        "url": "/sites/default/files/release_annual_report_2007_final.xlsx",
        "desc": "Field annual report 2007 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2006": {
        "url": "/sites/default/files/release_2006_annual_report.xlsx",
        "desc": "Field annual report 2006 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2005": {
        "url": "/sites/default/files/release_2005_annual_report.xlsx",
        "desc": "Field annual report 2005 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2004": {
        "url": "/sites/default/files/release_2004_annual_report.xlsx",
        "desc": "Field annual report 2004 (art. 113)",
        "format": "xlsx",
    },
    "annual_report_2003": {
        "url": "/sites/default/files/release_2003_annual_report.xlsx",
        "desc": "Field annual report 2003 (art. 113)",
        "format": "xlsx",
    },
    "structural_maps_2006": {
        "url": "/sites/default/files/structural_maps_2006.zip",
        "desc": "Structural maps 2006",
        "format": "zip",
    },
    "structural_maps_2005": {
        "url": "/sites/default/files/structural_maps_2005.zip",
        "desc": "Structural maps 2005",
        "format": "zip",
    },
    "structural_maps_2004": {
        "url": "/sites/default/files/structural_maps_2004.zip",
        "desc": "Structural maps 2004",
        "format": "zip",
    },
    "structural_maps_2003": {
        "url": "/sites/default/files/structural_maps.zip",
        "desc": "Structural maps 2003",
        "format": "zip",
    },

    # --- Reservoir characteristic grids (porosity + permeability per formation) ---
    # ARC grids
    "reservoir_knglg_kngls_phi": {"url": "/sites/default/files/2021-11/knglg_kngls_phi.zip", "format": "zip", "desc": "Porosity: Holland/Spijkenisse Greensand"},
    "reservoir_knns_phi":        {"url": "/sites/default/files/2021-11/knns_phi.zip", "format": "zip", "desc": "Porosity: Vlieland Sandstone"},
    "reservoir_knnsf_knnsp_phi": {"url": "/sites/default/files/2021-11/knnsf_knnsp_phi.zip", "format": "zip", "desc": "Porosity: Friesland/Bentheim Sandstone"},
    "reservoir_knnsg_phi":       {"url": "/sites/default/files/2021-11/knnsg_phi.zip", "format": "zip", "desc": "Porosity: Gildehaus Sandstone"},
    "reservoir_knnsl_phi":       {"url": "/sites/default/files/2021-11/knnsl_phi.zip", "format": "zip", "desc": "Porosity: De Lier Member"},
    "reservoir_knnsy_phi":       {"url": "/sites/default/files/2021-11/knnsy_phi.zip", "format": "zip", "desc": "Porosity: IJsselmonde Sandstone"},
    "reservoir_knnsb_phi":       {"url": "/sites/default/files/2021-11/knnsb_phi.zip", "format": "zip", "desc": "Porosity: Berkel Sandstone"},
    "reservoir_knnsr_knnsi_phi": {"url": "/sites/default/files/2021-11/knnsr_knnsi_phi.zip", "format": "zip", "desc": "Porosity: Rijswijk/Rijn Member"},
    "reservoir_rnrof_phi":       {"url": "/sites/default/files/2021-11/rnrof_phi.zip", "format": "zip", "desc": "Porosity: Röt Fringe Sandstone"},
    "reservoir_rnsob_phi":       {"url": "/sites/default/files/2021-11/rnsob_phi.zip", "format": "zip", "desc": "Porosity: Basal Solling Sandstone"},
    "reservoir_rbmh_phi":        {"url": "/sites/default/files/2021-11/rbmh_phi.zip", "format": "zip", "desc": "Porosity: Hardegsen Formation"},
    "reservoir_rbmdu_phi":       {"url": "/sites/default/files/2021-11/rbmdu_phi.zip", "format": "zip", "desc": "Porosity: Upper Detfurth Sandstone"},
    "reservoir_rbmdl_phi":       {"url": "/sites/default/files/2021-11/rbmdl_phi.zip", "format": "zip", "desc": "Porosity: Lower Detfurth Sandstone"},
    "reservoir_rbmvu_phi":       {"url": "/sites/default/files/2021-11/rbmvu_phi.zip", "format": "zip", "desc": "Porosity: Upper Volpriehausen Sandstone"},
    "reservoir_rbmvl_phi":       {"url": "/sites/default/files/2021-11/rbmvl_phi.zip", "format": "zip", "desc": "Porosity: Lower Volpriehausen Sandstone"},
    "reservoir_roslu_phi":       {"url": "/sites/default/files/2021-11/rosl_u_phi.zip", "format": "zip", "desc": "Porosity: Upper Slochteren Member"},
    "reservoir_rosll_phi":       {"url": "/sites/default/files/2021-11/rosll_phi.zip", "format": "zip", "desc": "Porosity: Lower Slochteren Member"},

    "reservoir_knglg_kngls_k":   {"url": "/sites/default/files/2021-11/knglg_kngls_k.zip", "format": "zip", "desc": "Permeability: Holland/Spijkenisse Greensand"},
    "reservoir_knns_k":          {"url": "/sites/default/files/2021-11/knns_k.zip", "format": "zip", "desc": "Permeability: Vlieland Sandstone"},
    "reservoir_knnsf_knnsp_k":   {"url": "/sites/default/files/2021-11/knnsf_knnsp_k.zip", "format": "zip", "desc": "Permeability: Friesland/Bentheim Sandstone"},
    "reservoir_knnsg_k":         {"url": "/sites/default/files/2021-11/knnsg_k.zip", "format": "zip", "desc": "Permeability: Gildehaus Sandstone"},
    "reservoir_knnsl_k":         {"url": "/sites/default/files/2021-11/knnsl_k.zip", "format": "zip", "desc": "Permeability: De Lier Member"},
    "reservoir_knnsy_k":         {"url": "/sites/default/files/2021-11/knnsy_k.zip", "format": "zip", "desc": "Permeability: IJsselmonde Sandstone"},
    "reservoir_knnsb_k":         {"url": "/sites/default/files/2021-11/knnsb_k.zip", "format": "zip", "desc": "Permeability: Berkel Sandstone"},
    "reservoir_knnsr_knnsi_k":   {"url": "/sites/default/files/2021-11/knnsr_knnsi_k.zip", "format": "zip", "desc": "Permeability: Rijswijk/Rijn Member"},
    "reservoir_rnrof_k":         {"url": "/sites/default/files/2021-11/rnrof_k.zip", "format": "zip", "desc": "Permeability: Röt Fringe Sandstone"},
    "reservoir_rnsob_k":         {"url": "/sites/default/files/2021-11/rnsob_k.zip", "format": "zip", "desc": "Permeability: Basal Solling Sandstone"},
    "reservoir_rbmh_k":          {"url": "/sites/default/files/2021-11/rbmh_k.zip", "format": "zip", "desc": "Permeability: Hardegsen Formation"},
    "reservoir_rbmdu_k":         {"url": "/sites/default/files/2021-11/rbmdu_k.zip", "format": "zip", "desc": "Permeability: Upper Detfurth Sandstone"},
    "reservoir_rbmdl_k":         {"url": "/sites/default/files/2021-11/rbmdl_k.zip", "format": "zip", "desc": "Permeability: Lower Detfurth Sandstone"},
    "reservoir_rbmvu_k":         {"url": "/sites/default/files/2021-11/rbmvu_k.zip", "format": "zip", "desc": "Permeability: Upper Volpriehausen Sandstone"},
    "reservoir_rbmvl_k":         {"url": "/sites/default/files/2021-11/rbmvl_k.zip", "format": "zip", "desc": "Permeability: Lower Volpriehausen Sandstone"},
    "reservoir_roslu_k":         {"url": "/sites/default/files/2021-11/rosl_u_k.zip", "format": "zip", "desc": "Permeability: Upper Slochteren Member"},
    "reservoir_rosll_k":         {"url": "/sites/default/files/2021-11/rosll_k.zip", "format": "zip", "desc": "Permeability: Lower Slochteren Member"},

    # ZMAP variants (same formations, different format)
    "reservoir_knns_phi_zmap":   {"url": "/sites/default/files/2021-11/knns_phi_zmap.zip", "format": "zip", "desc": "Porosity ZMAP: Vlieland Sandstone"},
    "reservoir_knns_k_zmap":     {"url": "/sites/default/files/2022-01/knns_k_zmap.zip", "format": "zip", "desc": "Permeability ZMAP: Vlieland Sandstone"},

    # --- Petrophysical analyses ---
    "petrophysical_analyses_xlsx": {
        "url": "/sites/default/files/petrofysische%20analyses.xlsx",
        "desc": "Petrophysical analyses spreadsheet",
        "format": "xlsx",
    },
    "petrophysical_logs": {
        "url": "/sites/default/files/petrophysical_logs.zip",
        "desc": "Petrophysical log playback ZIP",
        "format": "zip",
    },
    "poroperm_plots": {
        "url": "/sites/default/files/poroperm_plots.zip",
        "desc": "Porosity-permeability core analysis plots",
        "format": "zip",
    },

    # --- Misc docs ---
    "rock_eval_explanation": {
        "url": "/sites/default/files/rock-eval_explanation.pdf",
        "desc": "Rock-Eval analysis explanation (PDF)",
        "format": "pdf",
    },
    "vitrinite_explanation": {
        "url": "/sites/default/files/vitrinite%20reflectance_explanation.pdf",
        "desc": "Vitrinite reflectance explanation (PDF)",
        "format": "pdf",
    },
    "seismic_fees": {
        "url": "/sites/default/files/2023-03/Fees%20TNO%20Seismic%20Data%20Requests%202023.pdf",
        "desc": "Seismic data request fees (PDF)",
        "format": "pdf",
    },
    "shell_legend_1995": {
        "url": "/media/3367",
        "desc": "Shell Standard Legend 1995",
        "format": "unknown",
    },
}

# ─────────────────────────────────────────────
# B. DATACENTER — Playwright scraping targets
# ─────────────────────────────────────────────

DATACENTER_PAGES = {
    "borehole_overview": {
        "url": "/datacenter/brh-overview?lang=en",
        "desc": "Full list of all boreholes/wells with admin data",
        "strategy": "paginated_table",
    },
    "production_data": {
        "url": "/datacenter/?lang=en",
        "desc": "Production & injection data per well/field/licence",
        "strategy": "filter_and_export",
    },
}

# ─────────────────────────────────────────────
# C. REST API endpoints (require browser session)
# ─────────────────────────────────────────────

REST_ENDPOINTS = {
    "currently_drilling": "/brh-web/rest/brh/currentlydrilling?lang=en",
    # Additional endpoints to try once session is established via Playwright:
    # These are discovered by intercepting XHR in the datacenter JS app
}
