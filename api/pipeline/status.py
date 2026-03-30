"""GET /api/pipeline/status — Return pipeline status (cloud mode: always idle)."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from _lib.loader import json_response

STAGES = [
    {"stage": "download", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
    {"stage": "quality_control", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
    {"stage": "phasing", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
    {"stage": "global_ancestry", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
    {"stage": "local_ancestry", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
    {"stage": "analysis", "state": "pending", "progress": 0, "started_at": None, "completed_at": None, "error": None},
]


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        json_response(self, {
            "state": "idle",
            "stages": STAGES,
            "message": "Pipeline is not available in cloud deployment. Use local Docker setup to run bioinformatics tools.",
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
