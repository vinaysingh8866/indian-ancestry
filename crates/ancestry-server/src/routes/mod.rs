pub mod admixture;
pub mod ancestry;
pub mod genes;
pub mod pca;
pub mod pipeline;
pub mod populations;
pub mod samples;
pub mod selection;

use axum::Router;

use crate::state::AppState;

/// Build all API routes.
pub fn build_routes() -> Router<AppState> {
    Router::new()
        .merge(samples::routes())
        .merge(ancestry::routes())
        .merge(admixture::routes())
        .merge(pca::routes())
        .merge(selection::routes())
        .merge(pipeline::routes())
        .merge(populations::routes())
        .merge(genes::routes())
}
