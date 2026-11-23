#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

conda env create --file environment.yml

conda run -n gate-based-majorana-braiding python -m pip install \
    --no-deps \
    -r requirements-pip.txt

echo "finished."
echo "activate env with: conda activate gate-based-majorana-braiding"