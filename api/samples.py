"""GET /api/samples — List all samples."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import load_json, json_response


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        samples = load_json("samples_data.json")
        json_response(self, {"samples": samples, "total": len(samples)})

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
