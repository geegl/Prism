# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from sembr.matcher.callback import Match
from sembr.scorer.config import ScorerConfig
from sembr.scorer.scorer import ArticleScorer


def _match(article_id: str = "a1") -> Match:
    return Match(
        intent_id=1,
        article_id=article_id,
        score=0.91,
        payload={"title": "AI release", "body": "A model update shipped."},
    )


def test_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """ScorerConfig reads from Settings; defaults are sane."""
    from sembr.config import get_settings  # noqa: PLC0415

    get_settings.cache_clear()
    config = ScorerConfig()

    assert config.enabled is True
    assert config.min_score == 3.5
    assert config.weights == {
        "novelty": 0.2,
        "impact": 0.2,
        "practicality": 0.2,
        "credibility": 0.2,
        "timeliness": 0.2,
    }


def test_config_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """ScorerConfig respects env vars through Settings priority chain."""
    from sembr.config import get_settings  # noqa: PLC0415

    monkeypatch.setenv("SCORER_ENABLED", "false")
    monkeypatch.setenv("SCORER_MIN_SCORE", "5.0")
    get_settings.cache_clear()

    config = ScorerConfig()

    assert config.enabled is False
    assert config.min_score == 5.0


async def test_final_score_calculation(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "SCORER_W_NOVELTY",
        "SCORER_W_IMPACT",
        "SCORER_W_PRACTICALITY",
        "SCORER_W_CREDIBILITY",
        "SCORER_W_TIMELINESS",
    ):
        monkeypatch.setenv(key, "0.2")
    llm = AsyncMock()
    llm.summarize = AsyncMock(
        return_value=(
            '{"novelty":10,"impact":8,"practicality":6,'
            '"credibility":4,"timeliness":2}'
        )
    )
    scorer = ArticleScorer(llm_backend=llm, config=ScorerConfig())

    scored = await scorer.score_batch([_match()])

    assert len(scored) == 1
    assert scored[0].final_score == pytest.approx(6.0)
    assert scored[0].novelty == 10.0
    assert scored[0].timeliness == 2.0


async def test_llm_failure_fallback() -> None:
    llm = AsyncMock()
    llm.summarize = AsyncMock(side_effect=RuntimeError("llm down"))
    scorer = ArticleScorer(llm_backend=llm, config=ScorerConfig())
    matches = [_match("a1"), _match("a2")]

    scored = await scorer.score_batch(matches)

    assert [s.article_id for s in scored] == ["a1", "a2"]
    assert all(s.final_score == 5.0 for s in scored)
    assert all(
        (s.novelty, s.impact, s.practicality, s.credibility, s.timeliness)
        == (5.0, 5.0, 5.0, 5.0, 5.0)
        for s in scored
    )


async def test_empty_matches() -> None:
    llm = AsyncMock()
    scorer = ArticleScorer(llm_backend=llm, config=ScorerConfig())

    assert await scorer.score_batch([]) == []
