#!/bin/bash
# ApplyPilot Execution Script
# Usage: ./run.sh [arguments]
# E.g.:  ./run.sh --query "Software Engineer" --location "Dublin, Ireland"

# Activate virtual environment
source .venv/bin/activate

# Execute ApplyPilot
python main.py "$@"
