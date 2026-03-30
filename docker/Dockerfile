# =============================================================================
# ANI-ASI Ancestry Deconvolution Tool — Multi-stage Docker Build
# =============================================================================

# ---------------------------------------------------------------------------
# Stage 1: Build Rust backend
# ---------------------------------------------------------------------------
FROM rust:1.83-bookworm AS rust-builder
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY crates/ crates/
RUN cargo build --release --package ancestry-server

# ---------------------------------------------------------------------------
# Stage 2: Build frontend
# ---------------------------------------------------------------------------
FROM node:22-bookworm AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------------------------------------------------------------------------
# Stage 3: Final image — Python + bioinformatics tools
# ---------------------------------------------------------------------------
FROM python:3.12-bookworm

# Install bioinformatics tools available from apt
RUN apt-get update && apt-get install -y \
    bcftools \
    tabix \
    wget \
    curl \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Install plink2
RUN wget -q https://s3.amazonaws.com/plink2-assets/alpha6/plink2_linux_x86_64_20241222.zip \
    && unzip plink2_linux_x86_64_20241222.zip -d /usr/local/bin/ \
    && rm plink2_linux_x86_64_20241222.zip

WORKDIR /app

# Copy Rust binary from builder stage
COPY --from=rust-builder /app/target/release/ancestry-server /usr/local/bin/

# Copy frontend build from builder stage
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Set up Python sidecar
COPY python/ /app/python/
RUN pip install --no-cache-dir -r /app/python/requirements.txt

# Create data directories
RUN mkdir -p /app/data /app/results

# Expose ports: 3001 (Rust server) and 8001 (Python sidecar)
EXPOSE 3001 8001

# Start script
COPY docker/start.sh /app/start.sh
RUN chmod +x /app/start.sh

CMD ["/app/start.sh"]
