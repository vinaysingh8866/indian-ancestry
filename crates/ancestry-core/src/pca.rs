use ndarray::Array2;
use serde::{Deserialize, Serialize};

use crate::genotype::GenotypeMatrix;

/// Result of a principal component analysis on genotype data.
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PcaResult {
    /// Eigenvalues in descending order (variance explained by each PC).
    pub eigenvalues: Vec<f64>,
    /// Eigenvectors as columns: shape (n_snps, n_components).
    pub eigenvectors: Array2<f64>,
    /// Projected sample coordinates: shape (n_samples, n_components).
    pub projected: Array2<f64>,
    /// Proportion of variance explained by each component.
    pub variance_explained: Vec<f64>,
}

/// Compute PCA on a GenotypeMatrix.
///
/// Steps:
/// 1. Convert genotypes to f64 with mean imputation for missing values.
/// 2. Center each column (SNP) by subtracting its mean.
/// 3. Scale each column by dividing by its standard deviation (if nonzero).
/// 4. Compute the sample covariance matrix (n_samples x n_samples).
/// 5. Eigendecompose and extract the top `n_components` eigenvectors.
///
/// Uses a power iteration approach for eigendecomposition to avoid
/// dependency on LAPACK for the initial implementation.
pub fn compute_pca(genotypes: &GenotypeMatrix, n_components: usize) -> PcaResult {
    let n_samples = genotypes.n_samples;
    let n_snps = genotypes.n_snps;
    let n_components = n_components.min(n_samples).min(n_snps);

    // Step 1: Convert to f64 with imputation
    let mut x = genotypes.to_f64_imputed();

    // Step 2 & 3: Center and scale each column
    for j in 0..n_snps {
        let col = x.column(j);
        let mean = col.sum() / n_samples as f64;
        let mut col_mut = x.column_mut(j);
        col_mut -= mean;

        let variance = col_mut.iter().map(|&v| v * v).sum::<f64>() / n_samples as f64;
        let std_dev = variance.sqrt();
        if std_dev > 1e-10 {
            col_mut /= std_dev;
        }
    }

    // Step 4: Compute the Gram matrix (sample covariance): G = X * X^T / n_snps
    // This is n_samples x n_samples, much smaller than the SNP covariance matrix.
    let gram = x.dot(&x.t()) / n_snps as f64;

    // Step 5: Eigendecomposition via power iteration with deflation.
    let (eigenvalues, eigenvectors_gram) = power_iteration_deflation(&gram, n_components);

    // The eigenvectors of the Gram matrix give us the projected coordinates directly
    // (up to scaling by sqrt(eigenvalue)).
    let mut projected = Array2::zeros((n_samples, n_components));
    for k in 0..n_components {
        for i in 0..n_samples {
            projected[[i, k]] = eigenvectors_gram[[i, k]] * eigenvalues[k].sqrt().max(1e-20);
        }
    }

    // Compute eigenvectors in SNP space: V = X^T * U / sqrt(eigenvalue * n_snps)
    let mut eigenvectors = Array2::zeros((n_snps, n_components));
    for k in 0..n_components {
        if eigenvalues[k] > 1e-20 {
            let u_k = eigenvectors_gram.column(k);
            let scale = (eigenvalues[k] * n_snps as f64).sqrt();
            for j in 0..n_snps {
                let mut val = 0.0;
                for i in 0..n_samples {
                    val += x[[i, j]] * u_k[i];
                }
                eigenvectors[[j, k]] = val / scale;
            }
        }
    }

    // Variance explained
    let total_variance: f64 = eigenvalues.iter().sum::<f64>().max(1e-20);
    let variance_explained: Vec<f64> = eigenvalues.iter().map(|&ev| ev / total_variance).collect();

    PcaResult {
        eigenvalues,
        eigenvectors,
        projected,
        variance_explained,
    }
}

/// Power iteration with deflation to extract the top-k eigenpairs from a symmetric matrix.
///
/// Returns (eigenvalues, eigenvectors) where eigenvectors is (n x k).
fn power_iteration_deflation(matrix: &Array2<f64>, k: usize) -> (Vec<f64>, Array2<f64>) {
    let n = matrix.nrows();
    let max_iter = 1000;
    let tol = 1e-10;

    let mut mat = matrix.clone();
    let mut eigenvalues = Vec::with_capacity(k);
    let mut eigenvectors = Array2::zeros((n, k));

    for comp in 0..k {
        // Initialize with a vector that has some structure to break symmetry
        let mut v = ndarray::Array1::<f64>::zeros(n);
        for i in 0..n {
            v[i] = 1.0 + (i as f64) * 0.01;
        }
        let norm = v.iter().map(|&x| x * x).sum::<f64>().sqrt();
        v /= norm;

        let mut eigenvalue = 0.0;

        for _iter in 0..max_iter {
            // w = A * v
            let w = mat.dot(&v);

            // Eigenvalue estimate (Rayleigh quotient)
            let new_eigenvalue = v.dot(&w);

            // Normalize
            let norm = w.iter().map(|&x| x * x).sum::<f64>().sqrt();
            if norm < 1e-20 {
                break;
            }
            let new_v = &w / norm;

            // Check convergence
            let diff = (new_eigenvalue - eigenvalue).abs();
            eigenvalue = new_eigenvalue;
            v = new_v;

            if diff < tol {
                break;
            }
        }

        eigenvalues.push(eigenvalue.max(0.0));
        for i in 0..n {
            eigenvectors[[i, comp]] = v[i];
        }

        // Deflation: remove the component we just found
        // A = A - eigenvalue * v * v^T
        for i in 0..n {
            for j in 0..n {
                mat[[i, j]] -= eigenvalue * v[i] * v[j];
            }
        }
    }

    (eigenvalues, eigenvectors)
}

#[cfg(test)]
mod tests {
    use super::*;
    use ndarray::array;

    #[test]
    fn test_pca_basic() {
        // Create a simple genotype matrix
        let data = array![
            [0u8, 0, 2, 2, 0],
            [0, 0, 2, 2, 0],
            [2, 2, 0, 0, 2],
            [2, 2, 0, 0, 2],
        ];
        let gm = GenotypeMatrix::new(data);
        let result = compute_pca(&gm, 2);

        assert_eq!(result.eigenvalues.len(), 2);
        assert_eq!(result.projected.nrows(), 4);
        assert_eq!(result.projected.ncols(), 2);

        // The first PC should capture most of the variance
        assert!(result.variance_explained[0] > 0.5);
    }
}
