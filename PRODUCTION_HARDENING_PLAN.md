# Prism v1.1.1 Production Hardening Plan

> Codex audit identified 7 must-fix items. This plan addresses all of them with specific, testable deliverables.

## Overview

| # | Item | Severity | Effort |
|---|------|----------|--------|
| 1 | Scorer tests | FAIL | 30min |
| 2 | Daily report tests + API fixes | FAIL | 20min |
| 3 | Configuration normalization | FAIL | 15min |
| 4 | AIHOT documentation honesty | FAIL | 10min |
| 5 | Dashboard scorer monitoring | FAIL | 20min |
| 6 | Docker hardening | WARN | 10min |
| 7 | Error handling cleanup | WARN | 15min |

Total: ~2 hours

---

## 1. Scorer Tests (tests/test_scorer.py)

### Test cases required:

1. **test_scorer_passes_high_quality_articles** — ScoredArticle with all 5 dimensions > 5.0 should pass threshold
2. **test_scorer_filters_low_quality_articles** — ScoredArticle with all dimensions < 3.0 should be filtered
3. **test_scorer_llm_failure_fallback** — When LLM raises exception, all matches pass through with fallback scores (5.0)
4. **test_scorer_empty_matches_returns_empty** — Empty input list returns empty output
5. **test_scorer_config_reads_env_vars** — ScorerConfig reads SCORER_ENABLED, SCORER_MIN_SCORE, dimension weights from env
6. **test_scorer_config_defaults** — Default values: enabled=True, min_score=3.5, all weights=0.2
7. **test_scorer_final_score_calculation** — Weighted average computed correctly
8. **test_scorer_llm_parse_valid_json** — Parsing valid JSON response with 5 float scores
9. **test_scorer_llm_parse_invalid_json** — Malformed JSON falls back to default scores
10. **test_scorer_llm_parse_out_of_range** — Scores outside 1-10 are clamped

### Implementation:
- Mock the LLM backend (same pattern as tests/test_summarizer.py)
- Use real Match objects from sembr.matcher.callback
- Test ScorerConfig with monkeypatch.setenv

---

## 2. Daily Report Tests + API Fixes (tests/test_daily_report.py + API changes)

### Test cases required:

1. **test_daily_report_empty_day** — Returns date, total_matches=0, empty intents list
2. **test_daily_report_with_matches** — Returns grouped matches with correct structure
3. **test_daily_report_invalid_date_format** — Returns HTTP 422 (not 200)
4. **test_daily_report_qdrant_failure_graceful** — When Qdrant is unavailable, returns matches with empty article details
5. **test_daily_report_default_date_today** — No date param defaults to today

### API fixes in sembr/dashboard/routes.py:
- Add Pydantic response model for /api/dashboard/daily-report
- Validate date format: if not YYYY-MM-DD, raise HTTPException(422)
- Add try/except around Qdrant calls with explicit degradation field

### Pydantic models (in sembr/dashboard/schemas.py or daily_report.py):
```python
class DailyReportMatch(BaseModel):
    title: str
    url: str
    source: str | None
    snippet: str | None
    published_at: str | None
    score: float | None

class DailyReportIntent(BaseModel):
    intent_id: int
    intent_name: str
    intent_text: str
    matches: list[DailyReportMatch]

class DailyReportResponse(BaseModel):
    date: str
    total_matches: int
    intents: list[DailyReportIntent]
    degraded: bool = False  # True if Qdrant was unavailable
```

---

## 3. Configuration Normalization

### 3a. Add to .env.example:
```
# ── Quality Scorer ─────────────────────────────────────────────
# Multi-dimensional article quality scoring (learns from AIHOT's approach).
# Set SCORER_ENABLED=false to disable entirely (all matched articles pass through).
SCORER_ENABLED=true
# Minimum quality score (1-10 scale) for an article to reach the summarizer.
# Articles below this threshold are silently filtered.
SCORER_MIN_SCORE=3.5
# Dimension weights (must sum to 1.0). Override to emphasize what matters to you.
# SCORER_W_NOVELTY=0.2
# SCORER_W_IMPACT=0.2
# SCORER_W_PRACTICALITY=0.2
# SCORER_W_CREDIBILITY=0.2
# SCORER_W_TIMELINESS=0.2
```

### 3b. Fix ScorerConfig to use Settings:
- Change `sembr/scorer/config.py` to read from `sembr.config.Settings` instead of raw `os.environ`
- Import Settings, instantiate, read scorer_* fields
- Remove the silent `except (ValueError, KeyError)` that swallows invalid env values

### 3c. Update docs/configuration.md:
Add full scorer section with all variables, defaults, and explanations.

### 3d. Update docs/zh/configuration.md:
Chinese version of the same.

---

## 4. AIHOT Documentation Honesty

### Current state:
README claims "168 pre-curated AI sources" but the actual implementation is just 3 RSS feed URLs added via the API. The 168 sources are on AIHOT's side, not ours.

### Fix:
- Rewrite README AIHOT section to be accurate:
  - "3 AIHOT RSS feeds integrated (curated highlights, full stream, daily digest)"
  - "AIHOT monitors 168 curated sources on its end; Prism receives the filtered output via RSS"
  - Remove misleading "168 sources" count from Prism's source count
- Add `docs/modules/aihot.md` with:
  - What AIHOT is (link to original article)
  - Which 3 feeds we use and their URLs
  - How to verify feeds are working
  - Troubleshooting (feed down, no new articles)

---

## 5. Dashboard Scorer Monitoring

### 5a. Add scorer stats to snapshot (sembr/dashboard/read_model.py):
```python
# In build_snapshot(), add:
"scorer": {
    "enabled": settings.scorer_enabled,
    "min_score": settings.scorer_min_score,
    "articles_scored": app.state.scorer_stats.get("scored", 0),
    "articles_filtered": app.state.scorer_stats.get("filtered", 0),
    "articles_fallback": app.state.scorer_stats.get("fallback", 0),
    "avg_score": app.state.scorer_stats.get("avg_score", 0.0),
}
```

### 5b. Track stats in ArticleScorer (sembr/scorer/scorer.py):
- Add `self._stats` dict: scored, filtered, fallback, total_score
- Increment in `score_batch()`: scored on success, fallback on LLM failure, filtered after threshold check
- Expose via property `stats -> dict`

### 5c. Wire stats to app.state (sembr/main.py):
- After creating scorer, set `app.state.scorer_stats = scorer.stats`
- Or use a callback that updates app.state on each batch

### 5d. Display in dashboard (web/static/index.html + app.js):
- Add "Scorer" card in dashboard status strip
- Show: articles scored, filtered, fallback count, avg score
- Only visible when scorer is enabled

---

## 6. Docker Hardening

### 6a. Dockerfile changes:
```dockerfile
# Use slim base
FROM python:3.12-slim

# Add healthcheck
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Non-root user
RUN useradd -m -r appuser
USER appuser
```

### 6b. docker-compose.yml:
- Add healthcheck to api service
- Add healthcheck to qdrant service
- Keep existing mem_limit settings

### 6c. .env.example:
- Add comment about public deployment security
- Document SEMBR_BIND_ADDR=127.0.0.1 as recommended default

---

## 7. Error Handling Cleanup

### 7a. Fix `except BaseException`:
Files to fix:
- `sembr/summarizer/templates.py` line ~209: change to `except Exception`
- `sembr/db/sqlite.py` line ~100: change to `except Exception`

### 7b. Fix daily_report.py date validation:
```python
from datetime import date as _date
try:
    target_date = _date.fromisoformat(date_str)
except ValueError:
    raise HTTPException(status_code=422, detail=f"Invalid date format: {date_str!r}. Expected YYYY-MM-DD.")
```

### 7c. Remove TODO in sembr/api/fire.py:
- Read the TODO, understand what it says
- Either implement it or document why it's deferred
- Remove the comment

---

## Commit Strategy

Single commit: `fix: production hardening — tests, config, docs, monitoring, Docker`

All changes in one commit to keep the release clean.

## Verification

After all changes:
1. `docker compose build api` — must succeed
2. `docker compose up -d && curl localhost:8000/health` — must return 200
3. `grep -r 'except BaseException' sembr/` — must return empty
4. `grep 'SCORER_' .env.example` — must show all vars
5. `test -f docs/modules/scorer.md` — must exist
6. `test -f docs/modules/aihot.md` — must exist
7. `test -f tests/test_scorer.py` — must exist
8. `test -f tests/test_daily_report.py` — must exist
