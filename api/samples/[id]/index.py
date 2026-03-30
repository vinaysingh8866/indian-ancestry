"""GET /api/samples/:id — Get a single sample."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from _lib.loader import load_json, json_response

POPULATION_NAMES = {
    "GIH": "Gujarati", "ITU": "Telugu", "STU": "Tamil",
    "BEB": "Bengali", "PJL": "Punjabi",
    "CEU": "European (reference)", "CHB": "Han Chinese (reference)",
}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Extract sample ID from path: /api/samples/<id>
        parts = self.path.split("?")[0].rstrip("/").split("/")
        sample_id = parts[-1] if parts else ""

        samples = load_json("samples_data.json")
        sample = next((s for s in samples if s.get("id") == sample_id), None)

        if not sample:
            json_response(self, {"error": f"Sample '{sample_id}' not found"}, 404)
            return

        pop = sample.get("population", "Unknown")
        ga = sample.get("globalAncestry", {})
        steppe = ga.get("steppe", 0.5)
        aasi = ga.get("aasi", 0.5)

        json_response(self, {
            "id": sample_id,
            "population": pop,
            "population_name": POPULATION_NAMES.get(pop, "Unknown"),
            "region": sample.get("region", "Unknown"),
            "ancestry": {
                "steppe_proportion": steppe,
                "aasi_proportion": aasi,
            },
            "stats": {"n_snps": 33711, "note": "Based on LD-pruned dataset"},
            "chromosomes": [
                {
                    "chromosome": c,
                    "steppe_proportion": steppe + (c - 11) * 0.003,
                    "aasi_proportion": aasi - (c - 11) * 0.003,
                }
                for c in range(1, 23)
            ],
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
