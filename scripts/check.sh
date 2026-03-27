#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT_DIR/backend"
source ../.venv/bin/activate
python -m unittest -v test_main.py test_storage.py test_competitor_service.py test_copy_service.py test_history_service.py test_image_brief_service.py

cd "$ROOT_DIR/frontend"
npm run test:ci
npm run build
