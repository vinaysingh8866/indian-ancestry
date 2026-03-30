#!/bin/bash
set -e

echo "Starting Python sidecar..."
cd /app/python && python -m uvicorn sidecar.main:app --host 0.0.0.0 --port 8001 &

echo "Starting Rust server..."
STATIC_DIR=/app/frontend/dist DATA_DIR=/app/data RESULTS_DIR=/app/results ancestry-server &

wait
