#!/bin/bash
# Mac setup: run with  bash setup_mac.sh
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null; then
  echo "Python not found. Install it from https://www.python.org/downloads/ and run again."
  exit 1
fi
python3 --version
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
mkdir -p data
echo "Done. Next: python3 download_data.py"
