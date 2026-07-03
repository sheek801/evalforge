"""Scorer implementations: pluggable pass/fail + score judgments for an eval case."""

from evalforge.scorers.base import Scorer, ScorerContext
from evalforge.scorers.registry import get_scorer

__all__ = ["Scorer", "ScorerContext", "get_scorer"]
