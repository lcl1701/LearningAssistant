# Grill-Me 开发进度跟踪

> 本文件用于持续记录项目开发进度，供后续开发参考。
> 维护方式：每完成一项任务，将其标记为 ✅，并更新日期。

**最后更新**: 2026-08-10
**当前阶段**: P0 全部完成（4/4 + 真实 Redis 端到端联调通过）；P1 完成（DedupEngine / RSS 接入 / 周报发送）；待启动 P2

---

## 🎯 开发里程碑

| 阶段 | 主题 | 状态 | 预计周期 |
|------|------|------|---------|
| P0 | 飞书机器人接收→清洗→LLM摘要→存入飞书文档 | ✅ 完成 (4/4 + 真实 Redis 联调) | 2周 |
| P1 | 自动标签 + 关键观点 + Markmap 思维导图 | ✅ 完成 (DedupEngine/RSS/周报) | 1周 |
| P2 | 关联推荐 + 去重合并 | ⏳ | 1周 |
| P3 | RSSHub 自动拉取 | ⏳ | 1周 |
| P4 | RAG 问答式检索 | ⏳ | 1周 |
| P5 | 行动项 + 周报 | ⏳ | 1周 |
| P6 | 主题级思维导图 + 自定义标签体系 | ⏳ | 1周 |

---

## ✅ 已完成

### 已完成日期: 2026-08-07

| 功能 | 模块 | 说明 |
|------|------|------|
| **飞书文档真实写入 (P0-1)** | `src/services/feishu_client.py` | `_add_blocks_to_doc` 现真正调用 `CreateDocumentBlockChildrenRequest` 写入 blocks（标题/元信息/摘要/要点 bullet/行动项 ordered/标签 + divider），block_type 已正确标注（TEXT=1, HEADING1=3, BULLET=12, ORDERED=13, DIVIDER=22）；`article_processor` 传入完整 KnowledgeCardCreate 数据 |
| **飞书分享处理 (P0-2)** | `src/api/routes.py` | `_extract_share_url` 解析 `share_chat`/`share_user` 卡片提取原始链接（过滤飞书内部域名）→ 自动进流水线 |
| **`/weekly` 周报命令 (P0-3)** | `src/api/routes.py` | `/weekly` 与「周报」调用 WeeklyReviewGenerator 生成 + `format_weekly_card` + 发送紫色卡片 |
| 飞书文档写入测试 | `tests/test_feishu_client.py` | 新增 4 用例（text/heading/bullet/ordered/divider 构建 + 空段容错），共 8 用例 |
| API 路由增强 | `src/api/routes.py` | URL 自动检测 + 自动触发处理流水线；`/articles` 返回真实数据；`/articles/process` 可触发处理 |
| Webhook 命令 | `src/api/routes.py` | `/start` `/list` 帮助与文章列表 |
| 完成通知 | `src/pipeline/article_processor.py` | `_send_completion_notification` 发送绿色知识卡片 |
| Celery 任务 | `src/pipeline/tasks.py` | `process_article` `generate_weekly_review` `pull_rss_feeds` 全部实现 |
| RSS 抓取器 | `src/pipeline/rss_fetcher.py` | RSS 2.0 + Atom 解析，去重，Article 构建 |
| 存储增强 | `src/services/article_store.py` | content_hash (MD5)、get_links 去重支持 |
| Pydantic V2 修复 | `src/models/` | `class Config` → `model_config` 兼容 |
| 测试套件 | `tests/` (9文件, 65用例) | 覆盖 cleaner/store/processor/feishu/llm/rss/url/weekly/celery，全通过 ✅ |

### 已完成框架（早期）
- FastAPI 应用工厂 `api/fastapp.py` + 开发模式测试路由 `api/routes_test.py`
- 数据模型 `models/`：文章状态机、知识卡片、LLM 输出、Feishu 事件
- 内容清洗 `services/content_cleaner.py`（readability-lxml + BeautifulSoup）
- LLM 服务 `services/llm_service.py`（OpenAI/Anthropic 双协议，摘要+Markmap）
- 飞书客户端 `services/feishu_client.py`（发文本/卡片消息、创建文档）
- 存储 `services/article_store.py`（内存）
- 两阶段流水线 `pipeline/article_processor.py`（即时+完整）
- 周报生成 `pipeline/weekly_review.py`
- Celery 配置 `celery_app.py`（定时周报、每小时 RSS）
- 飞书配置教程 `docs/feishu_setup_guide.md`

---

## 🔄 进行中 / 🔍 待开发

### P0 — 基础功能收尾

- [x] **飞书文档真实写入 (✅ 2026-08-07)** `feishu_client._add_blocks_to_doc`
  - 已实现: 通过 `CreateDocumentBlockChildrenRequest` 将标题/元信息/摘要/要点/行动项/标签/分隔线真正写入飞书文档 blocks
  - 构建 helpers: `_text_block` (含 heading) / `_bullet_block` / `_ordered_block` / `_divider`
  - 已在 `article_processor.process_full` 传入完整 `KnowledgeCardCreate.model_dump()` 数据
- [x] **飞书分享处理 (✅ 2026-08-07)** `src/api/routes.py` `_extract_share_url`
  - 新增 `_extract_share_url(content, share_type)`: 解析 `share_chat`/`share_user` 卡片 → 提取非飞书域名的原始文章链接（过滤 feishu.cn/larksuite.com）→ 自动触发 process_fast 流水线
  - 6 用例覆盖 (weixin/zhihu/csdn/飞书内部链接跳过/空 JSON)
- [x] **`/weekly` 周报命令 (✅ 2026-08-07)** `src/api/routes.py`
  - `/weekly` 与 `/周报` 现调用 `WeeklyReviewGenerator.generate_report` → `format_weekly_card` → 发送飞书紫色卡片到当前 chat；失败时发错误提示
- [x] **Redis/Celery 真实 broker 联调 (✅ 2026-08-10)** `src/celery_app.py` + `src/pipeline/tasks.py`
  - **部署架构**: 工程代码全在 Windows，仅 Redis 在 WSL2 Ubuntu-22.04 里运行（`redis-server` 6.0.16），通过 WSL2 localhost 端口转发，代码 `REDIS_URL=redis://localhost:6379/0` 无需改动
  - 通过: Windows 的 redis-py 8.0.1 连 WSL Redis → PING True；任务 `pull_rss_feeds` 真实投递写入 Redis（`LLEN celery` 可见队列消息）；Windows 启动 worker 成功拉取并执行 `received → succeeded in 0.03s`；三大任务（`process_article`/`generate_weekly_review`/`pull_rss_feeds`）注册正常；broker 与 backend 均经真实 Redis 打通
  - **环境结论**: 
    - 启动 worker 必须用 `python -m celery -A src.celery_app:celery_app worker --pool=solo`（直接 `celery` 命令会用错 Python 环境，缺失 readability 等依赖导致崩溃）
    - Windows 上 Celery 需 `--pool=solo`（不支持默认 prefork）
    - 该 Python 环境实为 miniconda（`D:\softwwares\miniconda`），readability/llm 等依赖齐全
  - **P0 全部完成** ✅

### P1 - 关键增强

- [x] **5. DedupEngine 真实现 (✅ 2026-08-10)** `src/pipeline/dedup_engine.py`
  - 实现: embedding 余弦相似度去重/关联（`LLMService.generate_embedding` + numpy 余弦）
  - 双路径: ① 快速 MD5 精确哈希匹配 ② embedding 余弦相似度（阈值 `DEFAULT_SIMILARITY_THRESHOLD=0.85`）
  - API: `update_index` / `is_duplicate` / `find_similar`(≥阈值, top10) / `recommend_similar`(关联推荐)
  - 优雅降级: 无 embedding key 或 LLM 失败时回退到精确哈希去重，流水线不崩
  - `article_processor._process_full` 完成后调用 `dedup.update_index` 保持索引新鲜
  - `LLMService.generate_embedding` 新增 embeddings endpoint（OpenAI 协议）
  - 新增 `tests/test_dedup_engine.py`（6 用例：哈希/余弦/embedding 相似/正交不匹配）
  - 依赖: numpy（已加入 pyproject）
- [x] **6. RSS 拉取接入 Celery 任务 (✅ 2026-08-10)** `src/pipeline/tasks.py`
  - 实现: `pull_rss_feeds` 现在真正拉取——抓取 feed → 跳过已存在链接 → 存 store → 触发 `process_fast` 全流水线 → 返回 pulled 数
  - 配置: 新增 `RSS_FEED_URLS`（逗号分隔）、`RSS_NOTIFY_CHAT_IDS` 到 settings + .env.example
  - 定时: beat 每小时跑一次（已有）；失败自动重试 `retry(countdown=60)`
  - 新增 `tests/test_rss_pull_task.py`（2 用例：无 feed 配置 / 抓取+处理 wiring）
- [x] **7. 周报发送到飞书 (✅ 2026-08-10)** `src/pipeline/tasks.py`
  - 实现: `generate_weekly_review` 生成报告后，现把 `format_weekly_card` 卡片发送到 `RSS_NOTIFY_CHAT_IDS` 配置的群

### P1 完成 ✅（由 P0 收尾后的增强落地）

### P2 - 持久化与向量检索

- [ ] **9. PostgreSQL 存储**（替换内存 store）
- [ ] **10. Qdrant 向量库接入**（embedding 存取）

### P3 - RAG 与高级功能

- [ ] **11. RAG 问答** `/qa/ask`
  - 现状: 返回占位信息
  - 目标: Qdrant 检索 + LLM 生成答案，返回 sources
- [ ] **12. 主题级思维导图**（P6）
- [ ] **13. 自定义标签体系**（P6）
- [ ] **14. 飞书图片上传** `upload_image`

---

## 🧪 测试状态

- 测试总数: 73
- 通过: 73 ✅
- 测试文件:
  - `tests/test_content_cleaner.py` (5)
  - `tests/test_article_store.py` (8)
  - `tests/test_article_processor.py` (5)
  - `tests/test_feishu_client.py` (4)
  - `tests/test_llm_service.py` (6)
  - `tests/test_url_extraction.py` (8)
  - `tests/test_weekly_review.py` (4)
  - `tests/test_rss_fetcher.py` (4)
  - `tests/test_celery_tasks.py` (7)
  - `tests/test_dedup_engine.py` (6)
  - `tests/test_rss_pull_task.py` (2)
  - + (`tests/test_content_cleaner.py` 已计入)

> 运行: `python -m pytest tests/ -v`

---

## 🔧 环境依赖（后续开发可能需要）

- 需安装: `asgiref`（已在 tasks.py 移除依赖，等同层通过 loop 处理）
- 待引入: `qdrant-client`, `asyncpg`/`sqlalchemy`, `feedparser` 等

---

## 📌 备注 / 注意事项

- **Windows GBK**: 终端打印中文/emoji 可能 UnicodeEncodeError，输出重定向用 `PYTHONIOENCODING=utf-8`
- **.env**: LLM 走公司聚合 API `https://caret.arcsoft.com.cn/v1`（OpenAI 协议）
- **模型**：deepseek-v4-flash(摘要) / qwen3.6-pro(cheap) / qwen3-vl-embedding-8b(embedding)
- **Feishu webhook 需返回 challenge** 完成 URL 校验
- **内存 store 重启丢失**，P2 前谨慎重启验证流程
- **Celery beat** 已配周报(7天) + RSS(1小) 定时任务
