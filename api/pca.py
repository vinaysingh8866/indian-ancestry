"""GET /api/pca — Return PCA coordinates."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import load_json, json_response, parse_query


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_query(self.path)
        components_str = params.get("components", "1,2")
        parts = components_str.split(",")
        pc_x = int(parts[0]) if parts else 1
        pc_y = int(parts[1]) if len(parts) > 1 else 2

        data = load_json("pca_data.json")
        points = data.get("points", data.get("samples", []))
        variance = data.get("varianceExplained", data.get("variance_explained", []))

        # Assign x/y from coordinates array based on requested PCs
        samples = []
        for p in points:
            coords = p.get("coordinates", [])
            s = {**p}
            s["x"] = coords[pc_x - 1] if len(coords) >= pc_x else 0
            s["y"] = coords[pc_y - 1] if len(coords) >= pc_y else 0
            samples.append(s)

        var_x = variance[pc_x - 1] if len(variance) >= pc_x else 0
        var_y = variance[pc_y - 1] if len(variance) >= pc_y else 0

        json_response(self, {
            "samples": samples,
            "total": len(samples),
            "variance_explained": variance,
            "var_x": var_x,
            "var_y": var_y,
            "pc_x": pc_x,
            "pc_y": pc_y,
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
