"""GET /api/samples/:id/segments — Return local ancestry segments."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from _lib.loader import json_response, parse_query

CHR_LENGTHS_MB = [
    249, 243, 198, 191, 182, 171, 159, 146, 141, 136,
    135, 134, 115, 107, 103, 90, 84, 80, 59, 65, 48, 51,
]


def generate_segments(chr_num: int):
    idx = chr_num - 1
    if idx < 0 or idx >= len(CHR_LENGTHS_MB):
        chr_len = 100_000_000
    else:
        chr_len = CHR_LENGTHS_MB[idx] * 1_000_000

    segments = []
    pos = 0
    is_steppe = True
    seg_idx = 0

    while pos < chr_len:
        seg_len = [15_000_000, 8_000_000, 22_000_000, 5_000_000, 12_000_000][seg_idx % 5]
        end = min(pos + seg_len, chr_len)
        segments.append({
            "chromosome": chr_num,
            "start_bp": pos,
            "end_bp": end,
            "ancestry": "Steppe" if is_steppe else "AASI",
            "confidence": 0.95 if seg_idx % 3 == 0 else 0.88,
            "snp_count": seg_len // 5000,
        })
        pos = end
        is_steppe = not is_steppe
        seg_idx += 1

    return segments


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parts = self.path.split("?")[0].rstrip("/").split("/")
        # Path: /api/samples/<id>/segments
        sample_id = parts[-2] if len(parts) >= 2 else "unknown"
        params = parse_query(self.path)
        chr_num = int(params.get("chr", "1"))

        segments = generate_segments(chr_num)

        json_response(self, {
            "sample_id": sample_id,
            "chromosome": chr_num,
            "segments": segments,
            "summary": {
                "n_segments": len(segments),
                "steppe_proportion": 0.55,
                "aasi_proportion": 0.45,
                "mean_confidence": 0.92,
            },
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
