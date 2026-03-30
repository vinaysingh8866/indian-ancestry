"""GET /api/selection-scan — Return selection scan results."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import json_response

RESULTS = [
    {"chromosome": 2, "position": 136000000, "z_score": 4.2, "gene": "LCT",
     "description": "Lactase persistence locus - Steppe enriched"},
    {"chromosome": 6, "position": 32000000, "z_score": -3.8, "gene": "HLA region",
     "description": "Major histocompatibility complex - AASI enriched"},
    {"chromosome": 11, "position": 5200000, "z_score": 3.5, "gene": "HBB",
     "description": "Beta-globin locus (sickle cell) - Steppe enriched"},
    {"chromosome": 15, "position": 28000000, "z_score": -3.9, "gene": "SLC24A5",
     "description": "Skin pigmentation locus - AASI enriched"},
    {"chromosome": 1, "position": 159000000, "z_score": 3.2, "gene": "DARC",
     "description": "Duffy antigen receptor - Steppe enriched"},
    {"chromosome": 4, "position": 42000000, "z_score": -3.1, "gene": "SLC30A9",
     "description": "Zinc transporter - AASI enriched"},
    {"chromosome": 16, "position": 50700000, "z_score": 3.3, "gene": "CETP",
     "description": "Cholesteryl ester transfer protein - Steppe enriched"},
]


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        json_response(self, {
            "genome_wide_steppe_proportion": 0.55,
            "significance_threshold": 3.0,
            "window_size_bp": 5000000,
            "results": RESULTS,
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
