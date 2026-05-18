# SPDX-License-Identifier: Apache-2.0
"""Multi-dimensional article quality scorer.

Follows the AIHOT pattern: LLM rates each article on 5 dimensions
(novelty, impact, practicality, credibility, timeliness) using a compact
prompt, then code computes a weighted final score.

Designed as a pipeline stage between matcher and summarizer — articles
below the configured min_score threshold are filtered before summarization.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from sembr.matcher.callback import Match
from sembr.scorer.config import ScorerConfig

if TYPE_CHECKING:
    from sembr.summarizer.llm.base import BaseLLMBackend

logger = logging.getLogger(__name__)

# Compact scoring prompt — instructs the LLM to rate 5 dimensions as JSON.
# Kept under 300 chars to minimize token cost per article.
_SCORING_PROMPT = (
    "Rate this article on 5 dimensions (1-10 float each). "
    "Return ONLY valid JSON: "
    '{"novelty":X,"impact":X,"practicality":X,"credibility":X,"timeliness":X}\n'
    "Title: {title}\nSummary: {summary}"
)

# Default fallback scores when LLM call fails — all 5.0 (midpoint).
_FALLBACK_SCORES: dict[str, float] = {
    "novelty": 5.0,
    "impact": 5.0,
    "practicality": 5.0,
    "credibility": 5.0,
    "timeliness": 5.0,
}

_DIMENSIONS = ("novelty", "impact", "practicality", "credibility", "timeliness")


@dataclass
class ScoredArticle:
    """A Match enriched with per-dimension quality scores and a weighted final score."""

    intent_id: int
    article_id: str
    score: float  # original cosine similarity from matcher
    payload: dict
    # Per-dimension scores (1-10 scale)
    novelty: float
    impact: float
    practicality: float
    credibility: float
    timeliness: float
    # Weighted composite score
    final_score: float

    @classmethod
    def from_match(cls, match: Match, dimensions: dict[str, float], final_score: float) -> ScoredArticle:
        return cls(
            intent_id=match.intent_id,
            article_id=match.article_id,
            score=match.score,
            payload=match.payload,
            novelty=dimensions.get("novelty", 5.0),
            impact=dimensions.get("impact", 5.0),
            practicality=dimensions.get("practicality", 5.0),
            credibility=dimensions.get("credibility", 5.0),
            timeliness=dimensions.get("timeliness", 5.0),
            final_score=final_score,
        )

    def to_match(self) -> Match:
        """Convert back to a plain Match for downstream pipeline compatibility."""
        return Match(
            intent_id=self.intent_id,
            article_id=self.article_id,
            score=self.score,
            payload=self.payload,
        )


def _compute_final_score(dimensions: dict[str, float], weights: dict[str, float]) -> float:
    """Compute weighted average of dimension scores."""
    total = 0.0
    weight_sum = 0.0
    for dim, score in dimensions.items():
        w = weights.get(dim, 0.0)
        total += score * w
        weight_sum += w
    if weight_sum == 0:
        return 5.0
    return total / weight_sum


def _parse_llm_scores(raw: str) -> dict[str, float] | None:
    """Parse LLM JSON response into dimension scores. Returns None on failure."""
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    scores: dict[str, float] = {}
    for dim in _DIMENSIONS:
        val = data.get(dim)
        if val is None:
            return None
        try:
            score = float(val)
        except (TypeError, ValueError):
            return None
        # Clamp to valid range
        scores[dim] = max(1.0, min(10.0, score))
    return scores


def _build_prompt(match: Match) -> str:
    """Build the compact scoring prompt for a single article."""
    title = match.payload.get("title", "")[:200]
    summary = match.payload.get("body", "")[:500]
    return _SCORING_PROMPT.format(title=title, summary=summary)


class ArticleScorer:
    """Scores articles on 5 quality dimensions via LLM, then computes weighted final scores.

    Graceful degradation: if the LLM call fails for an article, it gets
    fallback scores (all 5.0) and passes through unchanged.
    """

    def __init__(self, llm_backend: BaseLLMBackend, config: ScorerConfig) -> None:
        self._llm = llm_backend
        self._config = config

    async def _score_one(self, match: Match) -> dict[str, float]:
        """Score a single article via LLM. Returns dimension scores dict."""
        prompt = _build_prompt(match)
        try:
            raw = await self._llm.summarize(prompt)
            parsed = _parse_llm_scores(raw)
            if parsed is not None:
                return parsed
            logger.warning(
                "ArticleScorer: LLM returned unparseable scores for article_id=%s; using fallback",
                match.article_id,
            )
        except Exception:
            logger.warning(
                "ArticleScorer: LLM scoring failed for article_id=%s; using fallback",
                match.article_id,
                exc_info=True,
            )
        return dict(_FALLBACK_SCORES)

    async def score_batch(self, matches: list[Match]) -> list[ScoredArticle]:
        """Score a batch of matches and return sorted by final_score descending.

        Falls back to pass-through (all 5.0) per-article if the LLM call fails.
        Never raises — errors are logged and the article gets fallback scores.
        """
        if not matches:
            return []

        weights = self._config.weights
        scored: list[ScoredArticle] = []
        n_fallback = 0

        for match in matches:
            dimensions = await self._score_one(match)
            if dimensions == _FALLBACK_SCORES:
                n_fallback += 1
            final = _compute_final_score(dimensions, weights)
            scored.append(ScoredArticle.from_match(match, dimensions, final))

        # Sort by final_score descending
        scored.sort(key=lambda s: s.final_score, reverse=True)

        # Log scoring stats
        if scored:
            avg_final = sum(s.final_score for s in scored) / len(scored)
            avg_dims: dict[str, float] = {}
            for dim in _DIMENSIONS:
                avg_dims[dim] = sum(getattr(s, dim) for s in scored) / len(scored)
            logger.info(
                "ArticleScorer: scored %d articles (%d fallback), "
                "avg_final=%.2f, avg_novelty=%.2f, avg_impact=%.2f, "
                "avg_practicality=%.2f, avg_credibility=%.2f, avg_timeliness=%.2f",
                len(scored),
                n_fallback,
                avg_final,
                avg_dims["novelty"],
                avg_dims["impact"],
                avg_dims["practicality"],
                avg_dims["credibility"],
                avg_dims["timeliness"],
            )

        return scored
