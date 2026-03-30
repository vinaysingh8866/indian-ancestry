"""GET /api/populations — Compute population statistics from samples data."""

from http.server import BaseHTTPRequestHandler
import math
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import load_json, json_response

POPULATION_NAMES = [
    ("PJL", "Punjabi", "Punjab"),
    ("GIH", "Gujarati", "Gujarat, Western India"),
    ("STU", "Tamil", "Tamil Nadu / Sri Lanka"),
    ("ITU", "Telugu", "Andhra Pradesh / Telangana"),
    ("BEB", "Bengali", "Bengal / Bangladesh"),
    ("Balochi", "Balochi", "Balochistan"),
    ("Brahui", "Brahui", "Balochistan"),
    ("Kalash", "Kalash", "Chitral, Pakistan"),
    ("Pathan", "Pathan", "Khyber Pakhtunkhwa"),
    ("Sindhi", "Sindhi", "Sindh, Pakistan"),
    ("Makrani", "Makrani", "Makran Coast"),
    ("CEU", "European (reference)", "Northern Europe"),
    ("CHB", "Han Chinese (reference)", "Beijing, China"),
]


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        samples = load_json("samples_data.json")

        # Accumulate per-population stats
        stats = {}
        for s in samples:
            pop = s.get("population")
            ga = s.get("globalAncestry")
            if not pop or not ga:
                continue
            steppe = ga.get("steppe")
            aasi = ga.get("aasi")
            if steppe is None or aasi is None:
                continue

            ivc = ga.get("ivc", 0)

            if pop not in stats:
                stats[pop] = {"count": 0, "steppe_sum": 0, "aasi_sum": 0, "ivc_sum": 0, "steppe_vals": []}
            stats[pop]["count"] += 1
            stats[pop]["steppe_sum"] += steppe
            stats[pop]["aasi_sum"] += aasi
            stats[pop]["ivc_sum"] += ivc
            stats[pop]["steppe_vals"].append(steppe)

        populations = []
        for code, name, region in POPULATION_NAMES:
            s = stats.get(code)
            if not s or s["count"] == 0:
                continue
            n = s["count"]
            mean_s = s["steppe_sum"] / n
            mean_a = s["aasi_sum"] / n
            std_s = 0.0
            if n >= 2:
                var = sum((v - mean_s) ** 2 for v in s["steppe_vals"]) / (n - 1)
                std_s = math.sqrt(var)
            mean_i = s["ivc_sum"] / n
            populations.append({
                "code": code,
                "name": name,
                "region": region,
                "n_samples": n,
                "mean_steppe": round(mean_s, 3),
                "mean_ivc": round(mean_i, 3),
                "mean_aasi": round(mean_a, 3),
                "std_steppe": round(std_s, 3),
            })

        json_response(self, {"populations": populations})

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
