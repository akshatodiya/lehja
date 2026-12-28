"""Lets the tests import from every folder."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / folder) for folder in ("", "calls", "words", "feelings", "judging", "listening")]
