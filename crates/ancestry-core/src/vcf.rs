use std::io::{BufRead, BufReader, Read};
use std::path::Path;

use anyhow::{Context, Result};
use flate2::read::MultiGzDecoder;

use crate::genotype::{GenotypeMatrix, SampleInfo, SnpInfo};

/// Result of parsing a VCF file.
pub struct VcfData {
    pub genotypes: GenotypeMatrix,
    pub snps: Vec<SnpInfo>,
    pub samples: Vec<SampleInfo>,
}

/// Read a VCF file (plain or gzipped/bgzipped) and return genotype data.
///
/// The VCF must have genotype (GT) fields. Each genotype is encoded as:
/// - 0 = homozygous reference (0/0 or 0|0)
/// - 1 = heterozygous (0/1 or 1/0 or 0|1 or 1|0)
/// - 2 = homozygous alternate (1/1 or 1|1)
/// - 255 = missing (./. or .|.)
pub fn read_vcf(path: &Path) -> Result<VcfData> {
    let file = std::fs::File::open(path)
        .with_context(|| format!("Failed to open VCF file: {}", path.display()))?;

    let ext = path
        .file_name()
        .and_then(|f| f.to_str())
        .unwrap_or("");

    if ext.ends_with(".gz") || ext.ends_with(".bgz") {
        let decoder = MultiGzDecoder::new(file);
        let reader = BufReader::new(decoder);
        parse_vcf_lines(reader)
    } else {
        let reader = BufReader::new(file);
        parse_vcf_lines(reader)
    }
}

/// Parse VCF content from any buffered reader using line-based parsing.
fn parse_vcf_lines<R: Read>(reader: BufReader<R>) -> Result<VcfData> {
    let mut samples: Vec<SampleInfo> = Vec::new();
    let mut snps: Vec<SnpInfo> = Vec::new();
    let mut genotype_rows: Vec<Vec<u8>> = Vec::new();
    let mut header_parsed = false;

    for line_result in reader.lines() {
        let line = line_result.context("Failed to read VCF line")?;

        // Skip meta-information lines (##)
        if line.starts_with("##") {
            continue;
        }

        // Parse header line (#CHROM ...)
        if line.starts_with("#CHROM") {
            let fields: Vec<&str> = line.split('\t').collect();
            // Standard VCF has 9 fixed columns, then sample names
            if fields.len() > 9 {
                samples = fields[9..]
                    .iter()
                    .map(|name| SampleInfo {
                        id: name.to_string(),
                        population: None,
                        region: None,
                    })
                    .collect();
            }
            header_parsed = true;
            continue;
        }

        if !header_parsed {
            continue;
        }

        // Parse data lines
        let fields: Vec<&str> = line.split('\t').collect();
        if fields.len() < 8 {
            continue; // Skip malformed lines
        }

        let chrom = fields[0].to_string();
        let position: u64 = fields[1].parse().unwrap_or(0);
        let id_field = fields[2];
        let ref_allele = fields[3].to_string();
        let alt_field = fields[4];
        let alt_allele = alt_field
            .split(',')
            .next()
            .unwrap_or(".")
            .to_string();

        let id_str = if id_field == "." || id_field.is_empty() {
            format!("{}:{}", chrom, position)
        } else {
            id_field.to_string()
        };

        snps.push(SnpInfo {
            chromosome: chrom,
            position,
            ref_allele,
            alt_allele,
            id: id_str,
        });

        // Parse genotypes if present (fields 9+)
        let n_samples = samples.len();
        let mut row = Vec::with_capacity(n_samples);

        if fields.len() > 9 {
            // Find the GT index in the FORMAT field
            let format_field = fields[8];
            let gt_index = format_field
                .split(':')
                .position(|f| f == "GT")
                .unwrap_or(0);

            for sample_field in &fields[9..] {
                let gt_str = sample_field
                    .split(':')
                    .nth(gt_index)
                    .unwrap_or("./.");
                row.push(parse_gt(gt_str));
            }
        }

        // Pad with missing if needed
        while row.len() < n_samples {
            row.push(255);
        }

        genotype_rows.push(row);
    }

    let n_samples = samples.len();
    let n_snps = snps.len();

    // Build the genotype matrix (samples x snps)
    let mut matrix = GenotypeMatrix::zeros(n_samples.max(1), n_snps.max(1));
    if n_samples > 0 && n_snps > 0 {
        matrix = GenotypeMatrix::zeros(n_samples, n_snps);
        for (snp_idx, row) in genotype_rows.iter().enumerate() {
            for (sample_idx, &gt) in row.iter().enumerate() {
                if sample_idx < n_samples && snp_idx < n_snps {
                    matrix.set(sample_idx, snp_idx, gt);
                }
            }
        }
    }

    Ok(VcfData {
        genotypes: matrix,
        snps,
        samples,
    })
}

/// Parse a genotype string (e.g., "0/1", "1|1", "./.") into a u8 dosage.
fn parse_gt(gt: &str) -> u8 {
    let alleles: Vec<&str> = if gt.contains('|') {
        gt.split('|').collect()
    } else {
        gt.split('/').collect()
    };

    if alleles.len() < 2 {
        return 255;
    }

    let a1 = alleles[0].parse::<u8>();
    let a2 = alleles[1].parse::<u8>();

    match (a1, a2) {
        (Ok(a), Ok(b)) => {
            // Simple biallelic dosage: count of alt alleles
            let val = a.min(1) + b.min(1);
            val.min(2)
        }
        _ => 255, // missing
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_gt() {
        assert_eq!(parse_gt("0/0"), 0);
        assert_eq!(parse_gt("0/1"), 1);
        assert_eq!(parse_gt("1/0"), 1);
        assert_eq!(parse_gt("1/1"), 2);
        assert_eq!(parse_gt("0|0"), 0);
        assert_eq!(parse_gt("0|1"), 1);
        assert_eq!(parse_gt("1|1"), 2);
        assert_eq!(parse_gt("./."), 255);
        assert_eq!(parse_gt(".|."), 255);
    }
}
