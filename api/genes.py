"""GET /api/genes — Return gene annotations for a genomic region."""

from http.server import BaseHTTPRequestHandler
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _lib.loader import json_response, parse_query

GENE_DB = {
    (2, 135000000, 137000000): [
        {"symbol": "LCT", "name": "Lactase", "chromosome": 2, "start": 135787850,
         "end": 135837183, "strand": "-", "description": "Lactase-phlorizin hydrolase"},
        {"symbol": "MCM6", "name": "MCM Complex Component 6", "chromosome": 2,
         "start": 135838690, "end": 135875750, "strand": "-",
         "description": "Contains regulatory enhancers for LCT"},
    ],
    (6, 31000000, 33000000): [
        {"symbol": "HLA-A", "name": "MHC Class I A", "chromosome": 6,
         "start": 29942470, "end": 29945884, "strand": "+", "description": "HLA class I antigen"},
        {"symbol": "HLA-DRB1", "name": "MHC Class II DR Beta 1", "chromosome": 6,
         "start": 32578775, "end": 32589848, "strand": "+", "description": "HLA class II antigen"},
    ],
    (15, 27500000, 28500000): [
        {"symbol": "SLC24A5", "name": "Solute Carrier 24A5", "chromosome": 15,
         "start": 28100919, "end": 28121437, "strand": "-",
         "description": "Skin pigmentation gene, key variant rs1426654"},
        {"symbol": "SLC12A1", "name": "Solute Carrier 12A1", "chromosome": 15,
         "start": 28166847, "end": 28264037, "strand": "+",
         "description": "Sodium-potassium-chloride cotransporter"},
    ],
}


def find_genes(chr_num, start, end):
    for (c, s, e), genes in GENE_DB.items():
        if c == chr_num and start <= e and end >= s:
            return genes
    return []


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_query(self.path)
        chr_num = int(params.get("chr", "2"))
        start = int(params.get("start", "135000000"))
        end = int(params.get("end", "137000000"))

        genes = find_genes(chr_num, start, end)

        json_response(self, {
            "region": {"chromosome": chr_num, "start": start, "end": end},
            "genes": genes,
        })

    def do_OPTIONS(self):
        json_response(self, {}, 204)

    def log_message(self, format, *args):
        pass
