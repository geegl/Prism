# SPDX-License-Identifier: Apache-2.0
"""Scorer configuration — reads from the central Settings object."""

from __future__ import annotations

from sembr.config import get_settings


class ScorerConfig:
    """Configuration for the multi-dimensional article scorer.

    Reads from the central ``Settings`` object so the full pydantic-settings
    priority chain (shell env > .env > sembr.yaml > defaults) and field
    validators are respected.

    Dimension weights default to 0.2 each (equal weighting). The scorer
    normalizes by the weight sum, so they do not need to add up to exactly 1.0.
    """

    enabled: bool
    min_score: float
    w_novelty: float
    w_impact: float
    w_practicality: float
    w_credibility: float
    w_timeliness: float

    def __init__(self) -> None:
        settings = get_settings()
        self.enabled = settings.scorer_enabled
        self.min_score = settings.scorer_min_score
        self.w_novelty = settings.scorer_w_novelty
        self.w_impact = settings.scorer_w_impact
        self.w_practicality = settings.scorer_w_practicality
        self.w_credibility = settings.scorer_w_credibility
        self.w_timeliness = settings.scorer_w_timeliness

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
