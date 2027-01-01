"""Vercel serverless entrypoint for Country World Studio Web Gateway."""

import sys
from pathlib import Path

# Add project root directory to sys.path so backend imports work on Vercel
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.vercel_proxy import app
