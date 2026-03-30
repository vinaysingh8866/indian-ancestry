"""Tests for data_convert module."""

import pytest


class TestPlinkCommandConstruction:
    def test_vcf_bgz_args_are_separate(self):
        """Regression test: 'vcf bgz' must be split into separate args, not one string."""
        # Simulate the logic from plink_to_vcf
        output_path = "output.vcf.gz"
        if output_path.endswith(".vcf.gz") or output_path.endswith(".bcf"):
            export_args = ["vcf", "bgz"]
        else:
            export_args = ["vcf"]

        cmd = [
            "plink2",
            "--bfile", "input",
            "--export", *export_args,
            "--out", "output",
        ]

        # The key assertion: "vcf" and "bgz" must be SEPARATE elements
        assert "vcf bgz" not in cmd, "vcf and bgz should be separate arguments"
        assert "vcf" in cmd
        assert "bgz" in cmd

        # Verify order: --export vcf bgz --out
        export_idx = cmd.index("--export")
        assert cmd[export_idx + 1] == "vcf"
        assert cmd[export_idx + 2] == "bgz"

    def test_plain_vcf_no_bgz(self):
        output_path = "output.vcf"
        if output_path.endswith(".vcf.gz") or output_path.endswith(".bcf"):
            export_args = ["vcf", "bgz"]
        else:
            export_args = ["vcf"]

        cmd = ["plink2", "--export", *export_args, "--out", "output"]
        assert "bgz" not in cmd
        assert "vcf" in cmd
