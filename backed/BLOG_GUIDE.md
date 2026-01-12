# Blog Generation Feature Guide

## 概述 (Overview)

博客生成功能允许用户从聊天历史和答题记录自动生成学习笔记和错题复习博客。所有生成的博客都包含引用来源，确保内容的可追溯性。

## 功能特性 (Features)

### 1. 从聊天历史生成学习笔记
- 自动提取对话主题并生成大纲
- 为每个章节检索相关知识库证据
- 生成结构化的Markdown博客
- 包含完整的引用来源（source/page/snippet/score）

### 2. 从答题记录生成错题复习
- 分析错题并提取薄弱知识点
- RAG检索相关知识点讲解
- 生成错题回顾 + 知识点讲解
- 包含完整的引用来源

### 3. 引用保障机制
- **强制引用**: 所有博客必须包含引用
- **紧急兜底**: 如果RAG未返回引用，自动从数据库获取前2个chunks并标记"证据不足"
- **自检机制**: 生成后自动检查引用完整性

### 4. Feature Flag控制
- 配置项: `BLOG_ENABLED` (默认: True)
- 可随时关闭功能进行回滚

## API端点 (API Endpoints)

### 基础URL
```
http://localhost:8000/api/v1/blog
```

### 认证
所有API需要JWT认证，在请求头中添加:
```
Authorization: Bearer <your_jwt_token>
```

---

## 1. 从聊天历史生成博客

**POST** `/blog/generate_from_chat`

### 请求参数

```json
{
  "conversation_id": "conv_123456",
  "blog_type": "study_notes",
  "length": "medium",
  "style": "formal",
  "language": "zh"
}
```

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| conversation_id | string | 是 | 对话会话ID | - |
| blog_type | string | 否 | 博客类型 | study_notes (默认) |
| length | string | 否 | 博客长度 | short/medium/long (默认: medium) |
| style | string | 否 | 写作风格 | formal/casual (默认: formal) |
| language | string | 否 | 语言 | zh/en (默认: zh) |

### curl示例

```bash
# 1. 先登录获取token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student@example.com",
    "password": "password123"
  }'

# 2. 使用返回的token生成博客
curl -X POST http://localhost:8000/api/v1/blog/generate_from_chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "conversation_id": "conv_123456",
    "blog_type": "study_notes",
    "length": "medium",
    "style": "formal",
    "language": "zh"
  }'
```

### 响应示例

```json
{
  "blog": {
    "id": 1,
    "user_id": 1,
    "conversation_id": "conv_123456",
    "source_type": "chat",
    "source_ref_id": null,
    "blog_type": "study_notes",
    "title": "RAG技术学习笔记",
    "status": "draft",
    "content_md": "# RAG技术学习笔记\n\n## 什么是RAG\n...",
    "citations_json": [
      {
        "doc_id": 1,
        "source": "RAG技术白皮书.pdf",
        "page": 5,
        "chunk_id": 123,
        "snippet": "检索增强生成（RAG）是一种结合检索和生成的技术...",
        "score": 0.85,
        "section_title": "RAG概述"
      }
    ],
    "trace_id": "uuid-xxx",
    "generation_params": {
      "length": "medium",
      "style": "formal",
      "language": "zh"
    },
    "published_at": null,
    "create_time": "2026-01-11T16:30:00",
    "update_time": "2026-01-11T16:30:00"
  },
  "citations": [
    {
      "doc_id": 1,
      "source": "RAG技术白皮书.pdf",
      "page": 5,
      "chunk_id": 123,
      "snippet": "检索增强生成（RAG）是一种结合检索和生成的技术...",
      "score": 0.85,
      "section_title": "RAG概述"
    }
  ],
  "message": "博客生成成功"
}
```

---

## 2. 从答题记录生成错题复习博客

**POST** `/blog/generate_from_attempt`

### 请求参数

```json
{
  "attempt_ids": [1, 2, 3],
  "blog_type": "wrong_answer_review",
  "length": "medium",
  "style": "formal",
  "language": "zh"
}
```

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| attempt_ids | array | 是 | 答题记录ID列表 | - |
| blog_type | string | 否 | 博客类型 | wrong_answer_review (默认) |
| length | string | 否 | 博客长度 | short/medium/long (默认: medium) |
| style | string | 否 | 写作风格 | formal/casual (默认: formal) |
| language | string | 否 | 语言 | zh/en (默认: zh) |

### curl示例

```bash
curl -X POST http://localhost:8000/api/v1/blog/generate_from_attempt \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "attempt_ids": [1, 2, 3],
    "blog_type": "wrong_answer_review",
    "length": "medium",
    "style": "formal",
    "language": "zh"
  }'
```

### 响应示例

```json
{
  "blog": {
    "id": 2,
    "user_id": 1,
    "conversation_id": null,
    "source_type": "quiz_attempt",
    "source_ref_id": 1,
    "blog_type": "wrong_answer_review",
    "title": "错题复习：向量检索, BM25算法, 重排序",
    "status": "draft",
    "content_md": "## 错题回顾\n\n### 错题 1\n...",
    "citations_json": [...],
    "trace_id": "uuid-yyy",
    "generation_params": {
      "length": "medium",
      "style": "formal",
      "language": "zh",
      "attempt_count": 3
    },
    "published_at": null,
    "create_time": "2026-01-11T16:35:00",
    "update_time": "2026-01-11T16:35:00"
  },
  "citations": [...],
  "message": "错题复习博客生成成功"
}
```

---

## 3. 获取博客详情

**GET** `/blog/{blog_id}`

### curl示例

```bash
curl -X GET http://localhost:8000/api/v1/blog/1 \
  -H "Authorization: Bearer <your_token>"
```

### 响应示例

```json
{
  "id": 1,
  "user_id": 1,
  "conversation_id": "conv_123456",
  "source_type": "chat",
  "blog_type": "study_notes",
  "title": "RAG技术学习笔记",
  "status": "draft",
  "content_md": "# RAG技术学习笔记\n\n...",
  "citations_json": [...],
  "create_time": "2026-01-11T16:30:00",
  "update_time": "2026-01-11T16:30:00"
}
```

---

## 4. 更新博客

**PUT** `/blog/{blog_id}`

### 请求参数

```json
{
  "title": "新标题（可选）",
  "content_md": "新的Markdown内容（可选）"
}
```

### curl示例

```bash
curl -X PUT http://localhost:8000/api/v1/blog/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "title": "RAG技术深度学习笔记",
    "content_md": "# RAG技术深度学习笔记\n\n更新后的内容..."
  }'
```

---

## 5. 发布博客

**POST** `/blog/{blog_id}/publish`

将博客状态从 `draft` 变为 `published`。

### curl示例

```bash
curl -X POST http://localhost:8000/api/v1/blog/1/publish \
  -H "Authorization: Bearer <your_token>"
```

### 响应示例

```json
{
  "id": 1,
  "status": "published",
  "published_at": "2026-01-11T16:40:00",
  ...
}
```

---

## 6. 获取博客列表

**GET** `/blog/`

### 查询参数

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| blog_type | string | 否 | 博客类型过滤 | study_notes/wrong_answer_review |
| status | string | 否 | 状态过滤 | draft/published |
| limit | int | 否 | 返回数量限制 | 默认: 20 |

### curl示例

```bash
# 获取所有博客
curl -X GET "http://localhost:8000/api/v1/blog/" \
  -H "Authorization: Bearer <your_token>"

# 只获取已发布的学习笔记
curl -X GET "http://localhost:8000/api/v1/blog/?blog_type=study_notes&status=published" \
  -H "Authorization: Bearer <your_token>"

# 获取最近10篇草稿
curl -X GET "http://localhost:8000/api/v1/blog/?status=draft&limit=10" \
  -H "Authorization: Bearer <your_token>"
```

### 响应示例

```json
{
  "total": 5,
  "blogs": [
    {
      "id": 1,
      "title": "RAG技术学习笔记",
      "blog_type": "study_notes",
      "status": "published",
      "create_time": "2026-01-11T16:30:00",
      ...
    },
    {
      "id": 2,
      "title": "错题复习：向量检索",
      "blog_type": "wrong_answer_review",
      "status": "draft",
      "create_time": "2026-01-11T16:35:00",
      ...
    }
  ]
}
```

---

## 完整工作流示例 (Complete Workflow)

### 场景1: 从聊天生成并发布学习笔记

```bash
# Step 1: 登录
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"password123"}' \
  | jq -r '.access_token')

# Step 2: 生成博客
BLOG_ID=$(curl -X POST http://localhost:8000/api/v1/blog/generate_from_chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "conversation_id": "conv_123456",
    "length": "medium",
    "style": "formal",
    "language": "zh"
  }' | jq -r '.blog.id')

# Step 3: 查看生成的博客
curl -X GET "http://localhost:8000/api/v1/blog/$BLOG_ID" \
  -H "Authorization: Bearer $TOKEN"

# Step 4: 编辑博客（可选）
curl -X PUT "http://localhost:8000/api/v1/blog/$BLOG_ID" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "title": "修改后的标题"
  }'

# Step 5: 发布博客
curl -X POST "http://localhost:8000/api/v1/blog/$BLOG_ID/publish" \
  -H "Authorization: Bearer $TOKEN"
```

### 场景2: 从错题生成复习博客

```bash
# 假设已有TOKEN

# 生成错题复习博客
curl -X POST http://localhost:8000/api/v1/blog/generate_from_attempt \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "attempt_ids": [1, 2, 3, 4, 5],
    "length": "long",
    "style": "casual",
    "language": "zh"
  }'
```

---

## 引用保障机制说明

### 正常流程
1. 用户请求生成博客
2. 系统通过RAG检索相关知识库内容
3. 生成博客时包含引用来源

### 紧急兜底流程
如果RAG未返回任何引用（citations为空）：
1. 系统自动从数据库获取前2个相关chunks
2. 将这些chunks标记为"证据不足-兜底"
3. 引用的score设置为0.1（低分标记）
4. 博客末尾添加警告标记

### 引用格式
每个引用包含：
- `doc_id`: 文档ID
- `source`: 来源文件名
- `page`: 页码（如果有）
- `chunk_id`: 切片ID
- `snippet`: 内容片段（150字）
- `score`: 相关度分数（0.0-1.0）
- `section_title`: 章节标题（如果有）

---

## Feature Flag配置

### 启用/禁用博客功能

在 `backed/config.py` 或 `.env` 文件中设置:

```python
# config.py
BLOG_ENABLED = True  # 启用博客功能
BLOG_ENABLED = False  # 禁用博客功能
```

或在 `.env` 文件中:
```
BLOG_ENABLED=true
```

### 检查功能状态

```bash
curl -X GET http://localhost:8000/ | jq '.features.blog_generation'
```

---

## 错误处理

### 常见错误码

| 状态码 | 错误 | 说明 | 解决方案 |
|--------|------|------|----------|
| 401 | Unauthorized | 未认证或token过期 | 重新登录获取新token |
| 403 | Forbidden | 博客功能未启用 | 检查BLOG_ENABLED配置 |
| 404 | Not Found | 对话或博客不存在 | 检查conversation_id或blog_id |
| 500 | Internal Server Error | 服务器错误 | 查看服务器日志 |

### 错误响应示例

```json
{
  "detail": "No messages found for conversation_id: conv_invalid"
}
```

---

## 数据库表结构

### blog_post表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户ID |
| conversation_id | VARCHAR(100) | 对话ID（可选） |
| source_type | ENUM | 来源类型: chat/quiz_attempt/study_session |
| source_ref_id | INT | 来源记录ID |
| blog_type | ENUM | 博客类型: study_notes/wrong_answer_review |
| title | VARCHAR(500) | 标题 |
| status | ENUM | 状态: draft/published |
| content_md | TEXT | Markdown内容 |
| citations_json | JSON | 引用来源JSON数组 |
| trace_id | VARCHAR(100) | 追踪ID |
| generation_params | JSON | 生成参数 |
| published_at | DATETIME | 发布时间 |
| create_time | DATETIME | 创建时间 |
| update_time | DATETIME | 更新时间 |

### blog_revision表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| blog_id | INT | 博客ID |
| version | INT | 版本号 |
| title | VARCHAR(500) | 标题 |
| content_md | TEXT | Markdown内容 |
| citations_json | JSON | 引用来源 |
| revision_note | TEXT | 修订说明 |
| create_time | DATETIME | 创建时间 |

---

## 性能优化建议

1. **批量生成**: 如果需要生成多篇博客，建议间隔1-2秒避免API限流
2. **长度选择**:
   - `short`: 3章节，生成快（~30秒）
   - `medium`: 5章节，平衡（~60秒）
   - `long`: 7章节，详细（~90秒）
3. **缓存**: 相同conversation_id的重复请求会生成不同内容（每次都是新的生成）

---

## 故障排查

### 问题1: 生成的博客没有引用

**原因**: 知识库为空或RAG检索失败

**解决方案**:
1. 检查数据库中是否有document_chunk数据
2. 查看服务器日志中的RAG检索信息
3. 即使RAG失败，系统也会自动兜底添加引用

### 问题2: 博客生成超时

**原因**: LLM响应慢或网络问题

**解决方案**:
1. 检查OPENAI_API_KEY配置
2. 检查OPENAI_BASE_URL网络连通性
3. 尝试使用`short`长度减少生成时间

### 问题3: 引用标记为"证据不足-兜底"

**原因**: RAG未检索到相关内容，触发了紧急兜底机制

**解决方案**:
1. 这是正常的保护机制，确保博客始终有引用
2. 可以手动编辑博客补充更准确的引用
3. 增加知识库内容以提高RAG检索质量

---

## 技术实现细节

### LLM输出规范化
所有LLM输出都经过`normalize_llm_output()`处理，确保返回纯字符串，避免dict/list导致的Pydantic验证错误。

### 引用检索流程
1. 使用EnhancedRAGService进行混合检索（向量+BM25）
2. 重排序（rerank）提高相关性
3. 提取top-k结果作为引用
4. 如果为空，触发DBChunkFallbackRetriever兜底

### 版本控制
每次更新博客时，旧版本自动保存到`blog_revision`表，支持版本回溯。

---

## 答辩演示建议

### 演示路径1: 完整流程演示
1. 展示聊天对话（提问RAG相关问题）
2. 调用`/blog/generate_from_chat`生成学习笔记
3. 展示生成的Markdown内容和引用列表
4. 强调引用的完整性（source/page/snippet/score）

### 演示路径2: 引用保障机制
1. 模拟RAG检索失败场景
2. 展示系统自动触发兜底机制
3. 展示"证据不足-兜底"标记
4. 说明这确保了博客永远不会缺少引用

### 演示路径3: Feature Flag控制
1. 展示`BLOG_ENABLED=True`时功能正常
2. 设置`BLOG_ENABLED=False`
3. 调用API返回403 Forbidden
4. 说明可随时回滚功能

---

## 联系与支持

如有问题，请查看:
- 服务器日志: `backed/logs/`
- API文档: http://localhost:8000/docs
- 数据库表: `blog_post`, `blog_revision`, `chat_history`

---

**文档版本**: 1.0
**最后更新**: 2026-01-11
**作者**: AI Teacher Team
