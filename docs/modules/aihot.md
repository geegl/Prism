# AIHOT

AIHOT is an external AI-industry monitoring service. Prism consumes it as RSS; AIHOT owns the upstream source list, ranking, deduplication, and daily editorial structure.

## Feeds

Prism can subscribe to the three public AIHOT RSS feeds as normal RSS feeds:

| Feed | URL | Use case |
|------|-----|----------|
| Selected | `https://aihot.virxact.com/feed.xml` | Curated latest items; best default for Prism intents |
| All | `https://aihot.virxact.com/feed/all.xml` | Full latest stream when recall matters more than noise |
| Daily | `https://aihot.virxact.com/feed/daily.xml` | Daily AI report archive |

AIHOT also accepts the common RSS discovery paths `/feed`, `/rss`, and `/feed.xml`; use the explicit XML URLs above in Prism so feed configuration stays clear.

## Flow

1. Add one or more AIHOT URLs as `source_type="rss"` feeds.
2. The regular RSS collector fetches the feed on its configured interval.
3. New items enter `pending_articles`, then the embedder writes vectors into Qdrant.
4. Matcher jobs compare intent vectors against the ingested AIHOT articles.
5. Matched articles pass through the scorer and summarizer like any other source.

AIHOT monitors a larger source set on its side. Prism receives only the RSS output and does not mirror or manage AIHOT's upstream source registry.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Feed has no new articles | Open the feed URL directly and confirm it has fresh `<item>` entries |
| Fetch errors in dashboard | Check RSSHub/proxy settings only if the URL is routed through a proxy; direct AIHOT URLs should not need RSSHub |
| Duplicate-looking items | Prism deduplicates by URL/title fingerprint; AIHOT may still publish related items from different original URLs |
| Low match volume | Use the Selected feed for precision, All feed for recall, and verify intent `lookback_seconds` covers the feed cadence |
| Empty article body | RSS entries may contain summaries rather than full source text; tune prompts and intents to rely on title/summary when needed |

AIHOT's public RSS/API surface is described on its Agent access page: <https://aihot.virxact.com/agent>.
