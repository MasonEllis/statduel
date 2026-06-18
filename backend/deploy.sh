#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REMOTE_HOST="${REMOTE_HOST:-mellis.io}"
REMOTE_DIR="/opt/statduel"
SERVICE="statduel-api"

echo "Deploying backend to ${REMOTE_HOST}:${REMOTE_DIR}..."

scp \
  "${SCRIPT_DIR}"/*.py \
  "${SCRIPT_DIR}/requirements.txt" \
  "${REMOTE_HOST}:${REMOTE_DIR}/"

ssh "${REMOTE_HOST}" bash -s <<EOF
set -euo pipefail
cd "${REMOTE_DIR}"
.venv/bin/pip install -q -r requirements.txt
sudo systemctl restart ${SERVICE}
systemctl is-active ${SERVICE}
curl -sf http://127.0.0.1:8081/api/health
echo
EOF

echo "Backend deploy complete."
