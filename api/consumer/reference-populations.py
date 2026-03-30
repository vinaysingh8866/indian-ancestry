"""GET /api/consumer/reference-populations — Return qpAdm proportions."""

from http.server import BaseHTTPRequestHandler
import json
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from _lib.loader import json_response

QPADM_PROPORTIONS = {
    "PJL":     {"ivc": 0.387, "steppe": 0.310, "aasi": 0.303},
    "GIH":     {"ivc": 0.397, "steppe": 0.274, "aasi": 0.329},
    "STU":     {"ivc": 0.400, "steppe": 0.166, "aasi": 0.434},
    "ITU":     {"ivc": 0.420, "steppe": 0.176, "aasi": 0.404},
    "BEB":     {"ivc": 0.215, "steppe": 0.206, "aasi": 0.579},
    "Balochi": {"ivc": 0.609, "steppe": 0.379, "aasi": 0.012},
    "Kalash":  {"ivc": 0.438, "steppe": 0.459, "aasi": 0.103},
    "Pathan":  {"ivc": 0.424, "steppe": 0.448, "aasi": 0.128},
    "Brahui":  {"ivc": 0.640, "steppe": 0.367, "aasi": 0.000},
    "Sindhi":  {"ivc": 0.472, "steppe": 0.364, "aasi": 0.163},
}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        json_response(self, {"populations": QPADM_PROPORTIONS})

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
