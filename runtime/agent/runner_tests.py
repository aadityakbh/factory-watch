"""Shared dependency for tests using the private player client."""

import sys
import unittest
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1] / "game/runner"
if RUNNER.exists():
    sys.path.insert(0, str(RUNNER))
requires_runner = unittest.skipUnless(
    RUNNER.exists(), "Requires the private game/runner player client"
)
