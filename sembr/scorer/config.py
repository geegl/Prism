# SPDX-License-Identifier: Apache-2.0
"""Scorer configuration — env-var driven with sensible defaults."""

from __future__ import annotations

import os


def _env_float(key: str, default: float) -> float:
    """Read a float from env; return default if missing or unparseable."""
    raw = os.environ.get(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key, "")
    if not raw:
        return default
    return raw.strip().lower() not in ("0", "false", "no")


class ScorerConfig:
    """Configuration for the multi-dimensional article scorer.

    All values are read from environment variables on instantiation so the
    config stays hot-reloadable through the Settings → .env chain.

    Dimension weights default to 0.2 each (equal weighting) and must sum
    to ~1.0 — the caller is responsible for keeping them balanced.
    """

    enabled: bool
    min_score: float
    w_novelty: float
    w_impact: float
    w_practicality: float
    w_credibility: float
    w_timeliness: float

    def __init__(self) -> None:
        self.enabled = _env_bool("SCORER_ENABLED", True)
        self.min_score = _env_float("SCORER_MIN_SCORE", 3.5)
        self.w_novelty = _env_float("SCORER_W_NOVELTY", 0.2)
        self.w_impact = _env_float("SCORER_W_IMPACT", 0.2)
        self.w_practicality = _env_float("SCORER_W_PRACTICALITY", 0.2)
        self.w_credibility = _env_float("SCORER_W_CREDIBILITY", 0.2)
        self.w_timeliness = _env_float("SCORER_W_TIMELINESS", 0.2)

    @property
    def weights(self) -> dict[str, float]:
        """Return dimension → weight mapping."""
        return {
            "novelty": self.w_novelty,
            "impact": self.w_impact,
            "practicality": self.w_practicality,
            "credibility": self.w_credibility,
            "timeliness": self.w_timeliness,
        }
