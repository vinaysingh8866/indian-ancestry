"""POST /api/consumer/analyze — Upload and analyze a genotype file.

This is the heavy function: uses numpy + scipy for ancestry estimation,
PCA projection, and health risk assessment.
"""

from http.server import BaseHTTPRequestHandler
import cgi
import json
import os
import pickle
import sys
import tempfile
import time
import uuid

# Add python/ to path so we can import sidecar.tools modules
_ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.join(_ROOT, "python"))

import numpy as np

from sidecar.tools.genotype_parser import parse_genotype_file
from sidecar.tools.ancestry_calculator import estimate_ancestry
from sidecar.tools.pca_projection import project_onto_pca
from sidecar.tools.health_risk import assess_health_risk

# === Reference data (lazy-loaded, cached across warm invocations) ===
_ref_data = None

REF_DIR = os.path.join(os.path.dirname(__file__), "_ref")
DATA_DIR = os.path.join(_ROOT, "api", "_data")

QPADM_PROPORTIONS = {
    "PJL":     (0.387, 0.310, 0.303),
    "GIH":     (0.397, 0.274, 0.329),
    "STU":     (0.400, 0.166, 0.434),
    "ITU":     (0.420, 0.176, 0.404),
    "BEB":     (0.215, 0.206, 0.579),
    "Balochi": (0.609, 0.379, 0.012),
    "Kalash":  (0.438, 0.459, 0.103),
    "Pathan":  (0.424, 0.448, 0.128),
    "Brahui":  (0.640, 0.367, 0.000),
    "Sindhi":  (0.472, 0.364, 0.163),
}

MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB


def load_reference_data():
    """Load pre-computed reference data. Cached across warm invocations."""
    global _ref_data
    if _ref_data is not None:
        return _ref_data

    cache_file = os.path.join(REF_DIR, "reference_cache.npz")
    idx_file = os.path.join(REF_DIR, "reference_cache_rsid_idx.pkl")

    if not os.path.exists(cache_file):
        raise FileNotFoundError(f"Reference cache not found: {cache_file}")

    data = np.load(cache_file, allow_pickle=True)
    with open(idx_file, "rb") as f:
        rsid_to_idx = pickle.load(f)

    _ref_data = {
        "rsids": data["rsids"].tolist(),
        "refs": data["refs"].tolist(),
        "alts": data["alts"].tolist(),
        "source_freqs": data["source_freqs"],
        "rsid_to_idx": rsid_to_idx,
        "pca_means": data["pca_means"],
        "pca_stds": data["pca_stds"],
        "pca_loadings": data["pca_loadings"],
        "pca_eigenvalues": data["pca_eigenvalues"],
        "pca_valid_snp_indices": data["pca_valid_snp_indices"],
        "pca_ref_coords": data["pca_ref_coords"],
        "pca_ref_pops": data["pca_ref_pops"],
    }
    return _ref_data


def run_analysis(file_path, ref):
    """Run the full analysis pipeline synchronously."""
    matched_indices, dosages, parse_meta, genotypes = parse_genotype_file(
        file_path,
        ref["rsids"],
        ref["refs"],
        ref["alts"],
        ref["rsid_to_idx"],
    )

    ancestry = estimate_ancestry(
        dosages,
        matched_indices,
        source_freqs=ref["source_freqs"],
        qpadm_proportions=QPADM_PROPORTIONS,
    )

    pca = project_onto_pca(
        dosages,
        matched_indices,
        pca_means=ref["pca_means"],
        pca_stds=ref["pca_stds"],
        pca_loadings=ref["pca_loadings"],
        pca_valid_snp_indices=ref["pca_valid_snp_indices"],
        pca_ref_coords=ref["pca_ref_coords"],
        pca_ref_pops=ref["pca_ref_pops"],
    )

    health = assess_health_risk(
        genotypes,
        ancestry,
        source_freqs=ref["source_freqs"],
        rsid_to_idx=ref["rsid_to_idx"],
        rsids=ref["rsids"],
        refs=ref["refs"],
        alts=ref["alts"],
    )

    return ancestry, pca, health, parse_meta


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        t0 = time.time()

        try:
            # Parse multipart form data
            content_type = self.headers.get("Content-Type", "")
            if "multipart/form-data" not in content_type:
                self._error(400, "Expected multipart/form-data")
                return

            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    "REQUEST_METHOD": "POST",
                    "CONTENT_TYPE": content_type,
                    "CONTENT_LENGTH": self.headers.get("Content-Length", "0"),
                },
            )

            file_item = form["file"]
            if not file_item.file:
                self._error(400, "No file uploaded")
                return

            content = file_item.file.read()
            if len(content) > MAX_UPLOAD_SIZE:
                self._error(413, f"File too large: {len(content)} bytes (max {MAX_UPLOAD_SIZE})")
                return

            # Save to temp file
            session_id = str(uuid.uuid4())
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt")
            tmp.write(content)
            tmp.close()

            try:
                # Load reference data
                ref = load_reference_data()

                # Run analysis
                ancestry, pca, health, parse_meta = run_analysis(tmp.name, ref)

                elapsed = int((time.time() - t0) * 1000)

                result = {
                    "session_id": session_id,
                    "ancestry": ancestry,
                    "pca": pca,
                    "health": health,
                    "metadata": parse_meta,
                    "processing_time_ms": elapsed,
                }

                self._json(result)
            finally:
                os.unlink(tmp.name)

        except FileNotFoundError as e:
            self._error(503, f"Reference data not available: {e}")
        except Exception as e:
            self._error(500, f"Analysis failed: {e}")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def _json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        self._json({"error": message}, status)

    def log_message(self, format, *args):
        pass
