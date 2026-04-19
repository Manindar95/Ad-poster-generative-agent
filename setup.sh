#!/usr/bin/env bash
set -e

echo "==> Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo "==> Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Checking .env..."
if [ ! -f .env ]; then
  cp .env.example .env
  echo "    Created .env from .env.example. Fill in DISCORD_TOKEN before starting."
fi

echo "==> Done. Run with:  source venv/bin/activate && python main.py"
