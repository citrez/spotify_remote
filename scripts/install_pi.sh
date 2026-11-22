#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

echo "Installing Raspberry Pi system packages..."
sudo apt-get update
sudo apt-get install -y \
  python3-venv \
  python3-rpi-lgpio \
  python3-spidev \
  python3-pil

if [[ -d .venv && -f .venv/pyvenv.cfg ]] && \
   ! grep -q '^include-system-site-packages = true$' .venv/pyvenv.cfg; then
  echo "The existing .venv does not expose Raspberry Pi's system GPIO/SPI packages." >&2
  echo "Move it aside, then rerun this script: mv .venv .venv.backup" >&2
  exit 1
fi

if [[ ! -d .venv ]]; then
  python3 -m venv --system-site-packages .venv
fi

echo "Installing Spotify Remote into .venv..."
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .

echo
echo "Install complete. Activate the environment with:"
echo "  cd '$REPO_DIR' && source .venv/bin/activate"
echo "Then test the display with:"
echo "  python scripts/check_display.py"
