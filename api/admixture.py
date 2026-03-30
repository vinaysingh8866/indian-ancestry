"""GET /api/admixture — Return ADMIXTURE results."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import load_json, json_response, parse_query


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_query(self.path)
        k = params.get("k", "3")
        data = load_json("admixture_data.json")

        available_k = data.get("available_k", [])
        k_data = data.get("data", {}).get(str(k), {})
        samples = k_data.get("samples", [])

        json_response(self, {
            "k": int(k),
            "samples": samples,
            "total": len(samples),
            "available_k": available_k,
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
