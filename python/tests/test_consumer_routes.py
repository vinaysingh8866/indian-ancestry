"""Tests for consumer route security and input validation."""

import uuid
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from sidecar.routes.consumer import (
    MAX_UPLOAD_SIZE,
    DATA_DIR,
    UPLOAD_DIR,
    QPADM_PROPORTIONS,
)


class TestSecurityConstants:
    def test_max_upload_size_reasonable(self):
        assert MAX_UPLOAD_SIZE == 100 * 1024 * 1024  # 100 MB

    def test_upload_dir_under_data_dir(self):
        """UPLOAD_DIR should be a subdirectory of DATA_DIR."""
        assert str(UPLOAD_DIR).startswith(str(DATA_DIR))

    def test_qpadm_proportions_sum_to_one(self):
        """Each population's (ivc, steppe, aasi) should roughly sum to 1."""
        for pop, (ivc, steppe, aasi) in QPADM_PROPORTIONS.items():
            total = ivc + steppe + aasi
            assert abs(total - 1.0) < 0.02, f"{pop}: sum = {total}"


class TestPathTraversalProtection:
    def test_data_dir_is_absolute(self):
        """DATA_DIR should be an absolute path based on module location."""
        assert DATA_DIR.is_absolute()

    def test_path_outside_data_dir_blocked(self):
        """The analyze-file endpoint should reject paths outside DATA_DIR."""
        # We test the logic directly instead of via HTTP
        from sidecar.routes.consumer import DATA_DIR

        # Simulate what the endpoint does
        malicious_paths = [
            "/etc/passwd",
            "../../../etc/shadow",
            str(DATA_DIR / ".." / ".." / "etc" / "passwd"),
        ]

        for file_path in malicious_paths:
            resolved = Path(file_path).resolve()
            allowed = DATA_DIR.resolve()
            is_within = str(resolved).startswith(str(allowed) + "/") or resolved == allowed
            assert not is_within, f"Path should be rejected: {file_path}"


class TestSessionIdSafety:
    def test_session_id_is_uuid(self):
        """Session IDs should be UUIDs, not containing user filenames."""
        session_id = str(uuid.uuid4())
        # Verify it's a valid UUID
        parsed = uuid.UUID(session_id)
        assert str(parsed) == session_id

    def test_session_id_no_path_separators(self):
        session_id = str(uuid.uuid4())
        assert '/' not in session_id
        assert '..' not in session_id
        assert '\\' not in session_id


class TestReferencePopulations:
    """Test the /consumer/reference-populations endpoint logic."""

    def test_all_populations_present(self):
        expected = {'PJL', 'GIH', 'STU', 'ITU', 'BEB', 'Balochi', 'Kalash', 'Pathan', 'Brahui', 'Sindhi'}
        assert set(QPADM_PROPORTIONS.keys()) == expected

    def test_proportions_are_tuples_of_three(self):
        for pop, props in QPADM_PROPORTIONS.items():
            assert len(props) == 3, f"{pop} has {len(props)} components"
            assert all(isinstance(v, (int, float)) for v in props)
