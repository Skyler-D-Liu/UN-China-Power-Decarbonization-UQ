"""
Run the full pipeline against the synthetic mock LEAP backend.

Works on any OS (no LEAP / pywin32 required) and takes about 5 minutes.
Numbers produced here are illustrative only.

Usage:
    python scripts/run_demo.py
"""

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
os.chdir(REPO_ROOT)

from power_decarb_uq.cli import main  # noqa: E402

if __name__ == '__main__':
    main(['--demo'])
