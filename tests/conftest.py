import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "ml"), str(ROOT / "experiments")]


def need(*relative):
    """Skip a test when generated data/models are absent (clean checkout before the pipeline has run)."""
    missing = [p for p in relative if not (ROOT / p).exists()]
    if missing:
        pytest.skip(f"run the pipeline first; missing {missing}")
    return [ROOT / p for p in relative]
