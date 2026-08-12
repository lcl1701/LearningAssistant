# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 📋 开发进度

> **查看完整开发进度清单：`docs/DEVELOPMENT_PROGRESS.md`**
> 每次开发前先读该文件确认当前阶段与任务状态；完成后更新它。

### 当前阶段：P0 + P1 完成
- ✅ P0 全部完成：飞书文档真实写入、飞书分享处理、`/weekly` 周报命令、真实 Redis 端到端联调（2026-08-10）
- ✅ P1 全部完成（2026-08-10）：DedupEngine embedding 去重、RSS 接入 Celery 任务、周报发送到飞书
- ⏳ 待启动（P2）：PostgreSQL 持久化 + Qdrant 向量库

## 开发任务速查（详见进度文档）

| 优先级 | 任务 | 模块 |
|--------|------|------|
| P0 ✅ | 飞书文档真实写入 (`_build_doc_blocks`) | `services/feishu_client.py` |
| P0 ✅ | 飞书分享链接处理 (`_extract_share_url`) | `api/routes.py` |
| P0 ✅ | `/weekly` 周报命令 (WeeklyReviewGenerator) | `api/routes.py` |
| P0 ✅ | Redis/Celery 真实 broker 联调 | `celery_app.py` + `pipeline/tasks.py` |
| P1 ✅ | DedupEngine embedding 去重 | `pipeline/dedup_engine.py` |
| P1 ✅ | RSS 抓取接入 Celery | `pipeline/tasks.py` |
| P1 ✅ | 周报发送到飞书 | `pipeline/tasks.py` |
| P2 | PostgreSQL + Qdrant 持久化 | `services/` |
| P3 | RAG 问答 `/qa/ask` | `api/routes.py` |

## Commands

```bash
# Run development server (auto-reload enabled)
python -m src.main

# Run tests
pytest

# Run a single test file
pytest tests/test_file.py -v

# Run with specific test name
pytest -k "test_summary" -v

# Install dependencies
pip install -e .

# Install dev dependencies (pytest, ruff, mypy)
pip install -e ".[dev]"

# Lint check
ruff check src/

# Type check
mypy src/
```

## Project Overview

Grill Me is a **Learning Assistant Agent** that collects articles from Chinese platforms (WeChat, Zhihu, CSDN), processes them through LLM, and stores structured knowledge cards in Feishu Docs.

### Architecture (FastAPI + Celery + Redis + PostgreSQL/Qdrant)

```
src/
  api/               # FastAPI routes & app factory
    fastapp.py       # App factory (CORS, lifespan, dev-mode test routes)
    routes.py        # /webhook/feishu (event receiver), /health, /articles, /qa/ask
    routes_test.py   # /api/v1/test/ping, /fetch, /stats (dev only)
  config/
    settings.py      # pydantic-settings, loaded from .env
  models/
    article.py       # Article, CleanedArticle, ArticleSource enum, ArticleStatus enum
    knowledge_card.py # KnowledgeCardCreate, KnowledgeCard (Feishu doc token model)
    llm.py           # SummaryOutput (summary, key_points, action_items, tags, markmap_markdown, golden_quotes)
    feishu.py        # FeishuEvent, FeishuMessage, FeishuCardMessage
  services/
    content_cleaner.py  # fetch_html -> extract_with_readability (readability-lxml) -> clean_text
    llm_service.py      # Dual-protocol (OpenAI AsyncOpenAI / Anthropic AsyncAnthropic), auto-detected
    feishu_client.py    # lark-oapi Client: send_text_message, send_card_message, create_document
    article_store.py    # In-memory dict store (PostgreSQL replacement planned)
  pipeline/
    article_processor.py # Stage 1 (process_fast): fetch+clean+quick_summary+instant_card
                         # Stage 2 (_process_full): full LLM -> dedup -> Feishu doc -> notify
    dedup_engine.py      # Placeholder for embedding-based similarity
    weekly_review.py     # WeeklyReviewGenerator: generate_report, format_weekly_card
    tasks.py             # Celery tasks: process_article, generate_weekly_review, pull_rss_feeds
  celery_app.py       # Celery app config with beat_schedule (weekly review, hourly RSS)
  main.py             # Entry point: uvicorn on port 8000, reload=True
```

## Key Design Decisions

### Two-Stage Processing Pipeline
1. **Stage 1 (process_fast)**: Fetch content -> quick LLM summary (first 3000 chars) -> send instant Feishu card -> trigger Stage 2
2. **Stage 2 (_process_full)**: Full LLM summary -> deduplication -> create Feishu document -> send completion notification

### Dual LLM Protocol Support
- `LLMService` auto-detects protocol: `ANTHROPIC_API_KEY` -> AsyncAnthropic, `OPENAI_API_KEY` -> AsyncOpenAI
- Settings: `llm_summary_model` (for full summaries), `llm_cheap_model` (for markmap/quick)
- Prompt-driven JSON output via `response_format={"type": "json_object"}` (OpenAI) or system prompt (Anthropic)

### Feishu Integration (lark-oapi)
- Use `lark_oapi.Client` (NOT WSClient which is for websockets)
- Pattern: `client.request(request)`, then check `response.success()`
- All API calls are async (await client.request)
- `send_text_message(chat_id, text)`, `send_card_message(chat_id, card_dict)`, `create_document(title, content_block)`
- `create_document` 会调用 `_add_blocks_to_doc` 把知识卡片写入文档 blocks（`_build_doc_blocks` 生成标题/摘要/要点 bullet/行动项 ordered/标签/分隔线；`BlockType`: TEXT=1, HEADING1=3, BULLET=12, ORDERED=13, DIVIDER=22）

### Content Cleaning (readability-lxml)
- `fetch_html(url)` -> `extract_with_readability(html, url)` -> `clean_text(raw_text)`
- Uses httpx.AsyncClient with realistic User-Agent (Chrome 120)
- BeautifulSoup removes script/style/nav/footer tags, keeps p/h1-h3/li/blockquote elements

## Important Nuances

- **Feishu webhook must return `{"challenge": body["challenge"]}`** for URL verification during setup
- **Localtunnel** recommended for dev: `npx localtunnel --port 8000` -> configure in Feishu Open Platform
- **`.env` file** must be at project root; LLM keys are required, Feishu keys required for bot features
- **Company aggregated API** at `https://caret.arcsoft.com.cn/v1` uses OpenAI protocol
- **Models used**: deepseek-v4-flash (summary), qwen3.6-pro (cheap), qwen3-vl-embedding-8b (embedding)
- **Windows users**: emoji in terminal may cause UnicodeEncodeError (GBK encoding)
- **Celery tasks** defined in `src/pipeline/tasks.py`, require Redis running for async execution
- **ArticleStore** is currently in-memory; all articles lost on restart. PostgreSQL migration planned.
- **DedupEngine** now uses embeddings + cosine similarity (numpy). Falls back to exact MD5 hash when embedding unavailable. Index is in-memory; Qdrant persistence planned (P2).

## Redis on Windows (WSL2) — reference 2026-08-10
- Redis runs in WSL2 Ubuntu-22.04 (`redis-server` 6.0.16); all project code stays on Windows, connecting via `localhost:6379` (WSL2 port forwarding, no config change needed).
- Start commands (from Windows):
  - Start Redis in WSL: `wsl -d Ubuntu-22.04 -- sudo service redis-server start`
  - Worker: `python -m celery -A src.celery_app:celery_app worker --pool=solo --loglevel=INFO`
  - Beat: `python -m celery -A src.celery_app:celery_app beat --loglevel=INFO`
- ⚠️ Must launch with `python -m celery` (bare `celery` may resolve to a different Python env lacking deps). Windows requires `--pool=solo`.
- Active Python env is miniconda at `D:\softwwares\miniconda`.

## Feishu Bot Setup (Quick Reference)

1. Create app at https://open.feishu.cn (Enterprise Self-built App)
2. Enable Bot capability
3. Get App ID & App Secret -> set `FEISHU_APP_ID` and `FEISHU_APP_SECRET` in .env
4. Configure Event Subscription: add `im.message.receive_v1`, set Request URL to `https://<tunnel>/api/v1/webhook/feishu`
5. Add permissions: `im:message`, `im:message:send_as_bot`, `docx:document`, `docx:document:create`, `drive:drive`
6. Publish the app
