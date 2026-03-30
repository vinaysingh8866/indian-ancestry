"""Shared utilities for Vercel serverless functions."""

import json
import os

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_data")
_cache = {}


def load_json(name: str):
    """Load a JSON file from api/_data/, with in-memory caching."""
    if name not in _cache:
        path = os.path.join(_DATA_DIR, name)
        with open(path) as f:
            _cache[name] = json.load(f)
    return _cache[name]


def json_response(handler, data, status=200):
    """Send a JSON response."""
    body = json.dumps(data)
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.end_headers()
    handler.wfile.write(body.encode())


def parse_query(path: str) -> dict:
    """Parse query parameters from a URL path."""
    from urllib.parse import urlparse, parse_qs

    parsed = urlparse(path)
    return {k: v[0] if len(v) == 1 else v for k, v in parse_qs(parsed.query).items()}
