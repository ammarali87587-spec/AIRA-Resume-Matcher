#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ ! -d venv ]; then
  python3 -m venv venv && source venv/bin/activate
  pip install -r requirements.txt
  [ -f data/AIRA_Match_Dataset.csv ] || python scripts/generate_dataset.py
  python scripts/train_model.py
else
  source venv/bin/activate
fi
python app.py
