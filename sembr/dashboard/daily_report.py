# SPDX-License-Identifier: Apache-2.0
"""Daily report builder for the dashboard.

Queries match_seen for a given date, fetches article payloads from Qdrant,
groups results by intent, and returns a structured dict for the frontend.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from sembr.vector_store.news import ALIAS_NAME as _NEWS_ALIAS

logger = logging.getLogger(__name__)


async def build_daily_report(
    conn: aiosqlite.Connection,
    qdrant_client: Any | None,
    target_date: str | None = None,
) -> dict:
    """Build a daily match report.

    Parameters
    ----------
    conn : aiosqlite.Connection
        Open DB connection.
    qdrant_client : AsyncQdrantClient or None
        Qdrant client for fetching article payloads. When None, articles
        are returned without body/title/url details.
    target_date : str or None
        ISO date ``YYYY-MM-DD``. Defaults to today (UTC).

    Returns
    -------
    dict
        ``{date, total_matches, intents: [{intent_id, intent_name, intent_text,
        matches: [{article_id, title, url, source, score, snippet, published_at}]}]``
    """
    degraded = False

    if target_date is None:
        target_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Validate date format
    try:
        datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        return {"date": target_date, "total_matches": 0, "intents": [],
                "degraded": False, "error": f"invalid date: {target_date!r}"}

    # Query match_seen joined with intents for the target date.
    # first_matched_at stores SQLite datetime format "YYYY-MM-DD HH:MM:SS".
    # Use half-open range [start, next_day) for correct day-boundary filtering.
    from datetime import timedelta as _td  # noqa: PLC0415
    _d = datetime.strptime(target_date, "%Y-%m-%d").date()
    _next = (_d + _td(days=1)).strftime("%Y-%m-%d")
    date_start = target_date + " 00:00:00"
    date_end = _next + " 00:00:00"
    async with conn.execute(
        "SELECT ms.intent_id, ms.article_id, ms.first_matched_at, "
        "       i.name, i.text "
        "FROM match_seen ms "
        "JOIN intents i ON i.id = ms.intent_id "
        "WHERE ms.first_matched_at >= ? AND ms.first_matched_at < ? "
        "ORDER BY ms.intent_id, ms.first_matched_at",
        (date_start, date_end),
    ) as cur:
        rows = await cur.fetchall()

    if not rows:
        return {"date": target_date, "total_matches": 0, "intents": [], "degraded": False}

    # Group by intent
    from collections import OrderedDict
    intents_map: OrderedDict[int, dict] = OrderedDict()

    for intent_id, article_id, matched_at, intent_name, intent_text in rows:
        if intent_id not in intents_map:
            intents_map[intent_id] = {
                "intent_id": intent_id,
                "intent_name": intent_name,
                "intent_text": intent_text,
                "matches": [],
            }
        intents_map[intent_id]["matches"].append({
            "article_id": article_id,
            "matched_at": matched_at,
            "title": None,
            "url": None,
            "source": None,
            "score": None,
            "snippet": None,
            "published_at": None,
        })

    # Batch-fetch article payloads from Qdrant
    all_article_ids: list[str] = []
    for intent_data in intents_map.values():
        for m in intent_data["matches"]:
            all_article_ids.append(m["article_id"])

    article_payloads: dict[str, dict] = {}
    if qdrant_client is None:
        degraded = True
    elif all_article_ids:
        # Deduplicate
        unique_ids = list(set(all_article_ids))
        try:
            points = await qdrant_client.retrieve(
                collection_name=_NEWS_ALIAS,
                ids=unique_ids,
                with_payload=True,
                with_vectors=False,
            )
            for p in points:
                pid = str(getattr(p, "id", ""))
                payload = getattr(p, "payload", {}) or {}
                body = payload.get("body", "")
                article_payloads[pid] = {
                    "title": payload.get("title", ""),
                    "url": payload.get("url", ""),
                    "source": payload.get("source", payload.get("feed_id")),
                    "snippet": (body[:200] + "…") if len(body) > 200 else body,
                    "published_at": payload.get("published_at"),
                }
        except Exception as exc:
            logger.warning("daily_report: qdrant retrieve batch failed: %s", exc)
            degraded = True

    # Fill in article details
    total_matches = 0
    intents_list = []
    for intent_data in intents_map.values():
        enriched_matches = []
        for m in intent_data["matches"]:
            aid = m["article_id"]
            detail = article_payloads.get(aid, {})
            enriched_matches.append({
                "article_id": aid,
                "title": detail.get("title", ""),
                "url": detail.get("url", ""),
                "source": detail.get("source"),
                "score": m["score"],
                "snippet": detail.get("snippet", ""),
                "published_at": detail.get("published_at"),
                "matched_at": m["matched_at"],
            })
        intent_data["matches"] = enriched_matches
        total_matches += len(enriched_matches)
        intents_list.append(intent_data)

    return {
        "date": target_date,
        "total_matches": total_matches,
        "intents": intents_list,
        "degraded": degraded,
    }
