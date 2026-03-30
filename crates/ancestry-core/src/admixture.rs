use std::fs;
use std::path::Path;

use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};

/// Result of ADMIXTURE analysis for a single sample.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AdmixtureResult {
    /// Sample identifier.
    pub sample_id: String,
    /// Population label (from .fam file, if available).
    pub population: String,
    /// Ancestry proportion for each K component. Sums to 1.0.
    pub components: Vec<f64>,
}

/// Parse ADMIXTURE output files.
///
/// ADMIXTURE produces a .Q file (space-separated matrix of ancestry proportions)
/// and we also need the .fam file for sample identifiers and population labels.
///
/// # Arguments
/// * `q_file` - Path to the .Q file (output of ADMIXTURE).
/// * `fam_file` - Path to the PLINK .fam file with sample info.
///
/// # Returns
/// A vector of `AdmixtureResult`, one per sample.
pub fn parse_admixture_output(q_file: &Path, fam_file: &Path) -> Result<Vec<AdmixtureResult>> {
    // Parse .fam file to get sample IDs and population labels.
    // .fam format: FamilyID IndividualID FatherID MotherID Sex Phenotype
    let fam_content = fs::read_to_string(fam_file)
        .with_context(|| format!("Failed to read .fam file: {}", fam_file.display()))?;

    let fam_entries: Vec<(String, String)> = fam_content
        .lines()
        .filter(|line| !line.is_empty())
        .map(|line| {
            let fields: Vec<&str> = line.split_whitespace().collect();
            let family_id = fields.first().copied().unwrap_or("unknown").to_string();
            let sample_id = fields.get(1).copied().unwrap_or("unknown").to_string();
            (family_id, sample_id)
        })
        .collect();

    // Parse .Q file: each line has K space-separated floats.
    let q_content = fs::read_to_string(q_file)
        .with_context(|| format!("Failed to read .Q file: {}", q_file.display()))?;

    let q_lines: Vec<Vec<f64>> = q_content
        .lines()
        .filter(|line| !line.is_empty())
        .map(|line| {
            line.split_whitespace()
                .filter_map(|val| val.parse::<f64>().ok())
                .collect()
        })
        .collect();

    if q_lines.len() != fam_entries.len() {
        anyhow::bail!(
            "Mismatch: .Q file has {} rows but .fam file has {} entries",
            q_lines.len(),
            fam_entries.len()
        );
    }

    let results = fam_entries
        .into_iter()
        .zip(q_lines)
        .map(|((population, sample_id), components)| AdmixtureResult {
            sample_id,
            population,
            components,
        })
        .collect();

    Ok(results)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Write;

    #[test]
    fn test_parse_admixture_output() {
        let dir = std::env::temp_dir().join("ancestry_test_admixture");
        let _ = fs::create_dir_all(&dir);

        let fam_path = dir.join("test.fam");
        let q_path = dir.join("test.3.Q");

        // Write test .fam file
        {
            let mut f = fs::File::create(&fam_path).unwrap();
            writeln!(f, "GIH HG00001 0 0 1 -9").unwrap();
            writeln!(f, "ITU HG00002 0 0 2 -9").unwrap();
            writeln!(f, "STU HG00003 0 0 1 -9").unwrap();
        }

        // Write test .Q file (K=3)
        {
            let mut f = fs::File::create(&q_path).unwrap();
            writeln!(f, "0.60 0.30 0.10").unwrap();
            writeln!(f, "0.20 0.70 0.10").unwrap();
            writeln!(f, "0.15 0.25 0.60").unwrap();
        }

        let results = parse_admixture_output(&q_path, &fam_path).unwrap();
        assert_eq!(results.len(), 3);

        assert_eq!(results[0].sample_id, "HG00001");
        assert_eq!(results[0].population, "GIH");
        assert_eq!(results[0].components.len(), 3);
        assert!((results[0].components[0] - 0.60).abs() < 1e-10);

        assert_eq!(results[1].population, "ITU");
        assert!((results[1].components[1] - 0.70).abs() < 1e-10);

        // Clean up
        let _ = fs::remove_dir_all(&dir);
    }
}
