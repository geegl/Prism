# SPDX-License-Identifier: Apache-2.0
"""Multi-dimensional article quality scorer.

Sits between matcher and summarizer in the pipeline:
  matcher → scorer → summarizer → notifier

The LLM rates each article on 5 dimensions (novelty, impact, practicality,
credibility, timeliness), then code computes a weighted final score.
Articles below SCORER_MIN_SCORE are filtered before summarization.
"""

from sembr.scorer.config import ScorerConfig
from sembr.scorer.scorer import ArticleScorer, ScoredArticle

__all__ = ["ArticleScorer", "ScoredArticle", "ScorerConfig"]
