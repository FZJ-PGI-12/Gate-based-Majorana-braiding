#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "[1/2] create conda environment..."
conda env create --file environment.yml

echo "[2/2] install pip packages..."
conda run --no-capture-output -n gate-based-majorana-braiding python -m pip install \
    --no-deps \
    -r requirements-pip.txt

echo "finished."
echo "activate env with: conda activate gate-based-majorana-braiding"
