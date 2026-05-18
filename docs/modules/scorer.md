# Scorer

The scorer is an optional quality gate between matcher and summarizer:

```
matcher matches -> ArticleScorer -> SummaryPipeline threshold filter -> summarizer
```

`ArticleScorer` receives `Match` objects, asks the configured LLM backend to score each article, computes a weighted final score in code, and returns `ScoredArticle` objects sorted by `final_score` descending. The summarizer pipeline then filters out articles below `SCORER_MIN_SCORE` before assembling the digest prompt.

## Dimensions

Each article is scored on a 1-10 float scale:

| Dimension | Meaning |
|-----------|---------|
| `novelty` | How new or non-obvious the information is |
| `impact` | Likely importance to the intent owner |
| `practicality` | Whether the article supports concrete decisions or action |
| `credibility` | Source and claim reliability |
| `timeliness` | Whether the item is fresh enough to matter now |

The LLM returns only the five raw dimensions as JSON. Final ranking is deterministic:

```
final_score = sum(dimension_score * dimension_weight) / sum(weights)
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `SCORER_ENABLED` | `true` | Enables the scorer stage during app startup |
| `SCORER_MIN_SCORE` | `3.5` | Minimum weighted score accepted by the summarizer pipeline |
| `SCORER_W_NOVELTY` | `0.2` | Weight for novelty |
| `SCORER_W_IMPACT` | `0.2` | Weight for impact |
| `SCORER_W_PRACTICALITY` | `0.2` | Weight for practicality |
| `SCORER_W_CREDIBILITY` | `0.2` | Weight for credibility |
| `SCORER_W_TIMELINESS` | `0.2` | Weight for timeliness |

Weights do not have to sum to exactly `1.0`; the scorer normalizes by the configured weight sum. If the effective weight sum is zero, the final score falls back to `5.0`.

## Fallback

Scoring must not break delivery. If an LLM call raises or returns invalid JSON, the article receives fallback dimension scores of `5.0` across all five dimensions. That yields a `final_score` of `5.0` with the default weights, so the article normally passes the default `SCORER_MIN_SCORE=3.5` threshold.

Fallbacks are logged with the article id. The original matcher `score`, `intent_id`, `article_id`, and payload are preserved.

## Monitoring

The scorer emits one INFO summary per batch with:

- number of articles scored
- number of fallback-scored articles
- average final score
- average score per dimension

Per-article LLM failures and unparseable responses are WARNING logs. Use the dashboard Logs view or container logs to watch fallback rates; sustained fallback usually means the LLM endpoint, API key, timeout, or response format is unhealthy.
