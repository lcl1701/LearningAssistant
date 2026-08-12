# Grill Me — 学习助手 Agent

> 自动整理你读过的好文章，构建个人飞书知识库。

## 项目架构

```
src/
├── api/              # FastAPI 路由 & 应用工厂
│   ├── routes.py     # Webhook 接收、RAG 问答、健康检查
│   └── fastapp.py    # FastAPI 应用工厂
├── config/
│   └── settings.py   # pydantic-settings 全局配置
├── models/           # Pydantic 数据模型
│   ├── article.py    # 文章实体 & 状态机
│   ├── knowledge_card.py  # 知识卡片模型
│   ├── llm.py        # LLM 结构化输出
│   └── feishu.py     # 飞书事件 & 消息模型
├── services/         # 核心服务层
│   ├── content_cleaner.py  # 正文提取 (Readability)
│   ├── llm_service.py      # LLM 调用 (摘要/标签/Markmap)
│   ├── feishu_client.py    # 飞书 API (消息/文档)
│   └── article_store.py    # 文章存储 (PostgreSQL 就绪)
├── pipeline/         # 处理流水线
│   ├── article_processor.py  # 主编排器 (即时+完整)
│   ├── dedup_engine.py       # 去重引擎
│   ├── weekly_review.py      # 周报生成
│   └── tasks.py              # Celery 异步任务
├── celery_app.py     # Celery 配置 (定时任务)
└── main.py           # 应用入口
```

## P0 功能 (已完成代码框架)

| 功能 | 状态 | 说明 |
|------|------|------|
| 飞书机器人接收转发 | ✅ 框架 | FeishuClient 消息发送/接收 |
| 内容清洗 | ✅ 框架 | ContentCleaner (fetch+Readability+净化) |
| LLM 摘要 | ✅ 框架 | LLMService (OpenAI/Claude 兼容) |
| 即时反馈卡片 | ✅ 框架 | 30秒速读摘要 + 评分 |
| 知识卡片入库 | ✅ 框架 | 飞书文档创建 |
| Celery 任务队列 | ✅ 配置 | 定时周报 + RSS 拉取 |

## 快速开始

```bash
# 1. 复制环境变量
cp .env.example .env

# 2. 配置 .env (飞书 APP / LLM API Key / 数据库)

# 3. 运行
python -m src.main
```

## 开发路线

- **P0** (2周): 飞书机器人接收 → 内容清洗 → LLM摘要 → 存入飞书文档
- **P1** (1周): 自动标签 + 关键观点 + Markmap 思维导图
- **P2** (1周): 关联推荐 + 去重合并
- **P3** (1周): RSSHub 自动拉取
- **P4** (1周): RAG 问答式检索
- **P5** (1周): 行动项 + 周报
- **P6** (1周): 主题级思维导图 + 自定义标签体系

## 技术栈

- **Backend**: Python FastAPI + Celery + Redis
- **LLM**: Claude 4 (摘要) + GPT-4o-mini (辅助)
- **Database**: PostgreSQL + Qdrant (向量) + Redis (队列)
- **Feishu SDK**: lark-oapi
- **Content**: readability-lxml

## 许可证

MIT
