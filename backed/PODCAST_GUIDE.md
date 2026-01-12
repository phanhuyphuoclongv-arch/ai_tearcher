# Podcast Generation Feature Guide

## 概述 (Overview)

播客生成功能允许用户从聊天历史、答题记录和博客文章自动生成适合朗读的播客稿。后端生成文本脚本，前端使用浏览器 Web Speech API 进行朗读播放。

## 功能特性 (Features)

### 1. 从聊天历史生成播客
- 自动提取对话主题并生成播客标题
- 将对话内容转换为口语化讲解式播客稿
- 包含开场、核心要点、例子、总结和3个自测题
- 支持不同风格（讲解式/复习式）和语速

### 2. 从答题记录生成错题复习播客
- 分析错题并提取薄弱知识点
- 生成错题回顾和知识点讲解
- 包含错因分析、正确思路和练习题
- 适合复习巩固

### 3. 从博客生成播客
- 将书面博客文章转为口语化播客稿
- 保留核心知识点，用更生动的方式讲解
- 适合听觉学习

### 4. 前端朗读播放
- 使用浏览器 Web Speech API (speechSynthesis)
- 无需外部TTS服务，不依赖网络
- 支持选择不同语音、调整语速
- 播放控制：播放/暂停/停止

### 5. Feature Flag控制
- 配置项: `PODCAST_ENABLED` (默认: True)
- 可随时关闭功能进行回滚

## API端点 (API Endpoints)

### 基础URL
```
http://localhost:8000/api/v1/podcast
```

### 认证
所有API需要JWT认证，在请求头中添加:
```
Authorization: Bearer <your_jwt_token>
```

---

## 1. 从聊天历史生成播客

**POST** `/podcast/generate_from_chat`

### 请求参数

```json
{
  "conversation_id": "conv_123456",
  "style": "lecture",
  "language": "zh",
  "speed": "normal"
}
```

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| conversation_id | string | 是 | 对话会话ID | - |
| style | string | 否 | 播客风格 | lecture(讲解式) / review(复习式) (默认: lecture) |
| language | string | 否 | 语言 | zh / en (默认: zh) |
| speed | string | 否 | 语速 | slow / normal / fast (默认: normal) |

### curl示例

```bash
# 1. 先登录获取token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "student@example.com",
    "password": "password123"
  }'

# 2. 使用返回的token生成播客
curl -X POST http://localhost:8000/api/v1/podcast/generate_from_chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "conversation_id": "conv_123456",
    "style": "lecture",
    "language": "zh",
    "speed": "normal"
  }'
```

### 响应示例

```json
{
  "episode": {
    "id": 1,
    "user_id": 1,
    "source_type": "chat",
    "source_ref_id": "conv_123456",
    "title": "RAG技术学习播客",
    "script_md": "# RAG技术学习播客\n\n你好，我是你的AI助教...",
    "script_plain": "RAG技术学习播客\n\n你好，我是你的AI助教...",
    "duration_est_sec": 180,
    "voice": null,
    "status": "draft",
    "create_time": "2026-01-11T17:00:00",
    "update_time": "2026-01-11T17:00:00"
  },
  "message": "播客生成成功"
}
```

---

## 2. 从答题记录生成错题复习播客

**POST** `/podcast/generate_from_attempt`

### 请求参数

```json
{
  "attempt_id": 1,
  "style": "review",
  "language": "zh",
  "speed": "normal"
}
```

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| attempt_id | int | 是 | 答题记录ID | - |
| style | string | 否 | 播客风格 | review (默认) |
| language | string | 否 | 语言 | zh / en (默认: zh) |
| speed | string | 否 | 语速 | slow / normal / fast (默认: normal) |

### curl示例

```bash
curl -X POST http://localhost:8000/api/v1/podcast/generate_from_attempt \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "attempt_id": 1,
    "style": "review",
    "language": "zh",
    "speed": "normal"
  }'
```

---

## 3. 从博客生成播客

**POST** `/podcast/generate_from_blog`

### 请求参数

```json
{
  "blog_id": 1,
  "style": "lecture",
  "language": "zh",
  "speed": "normal"
}
```

### curl示例

```bash
curl -X POST http://localhost:8000/api/v1/podcast/generate_from_blog \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "blog_id": 1,
    "style": "lecture",
    "language": "zh",
    "speed": "normal"
  }'
```

---

## 4. 获取播客详情

**GET** `/podcast/{episode_id}`

### curl示例

```bash
curl -X GET http://localhost:8000/api/v1/podcast/1 \
  -H "Authorization: Bearer <your_token>"
```

---

## 5. 更新播客

**PUT** `/podcast/{episode_id}`

### 请求参数

```json
{
  "title": "新标题（可选）",
  "script_md": "新的Markdown内容（可选）",
  "voice": "语音选择（可选）"
}
```

### curl示例

```bash
curl -X PUT http://localhost:8000/api/v1/podcast/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your_token>" \
  -d '{
    "title": "RAG技术深度学习播客"
  }'
```

---

## 6. 标记播客为可播放状态

**POST** `/podcast/{episode_id}/ready`

### curl示例

```bash
curl -X POST http://localhost:8000/api/v1/podcast/1/ready \
  -H "Authorization: Bearer <your_token>"
```

---

## 7. 获取播客列表

**GET** `/podcast/`

### 查询参数

| 参数 | 类型 | 必填 | 说明 | 可选值 |
|------|------|------|------|--------|
| status | string | 否 | 状态过滤 | draft / ready |
| limit | int | 否 | 返回数量限制 | 默认: 20 |

### curl示例

```bash
# 获取所有播客
curl -X GET "http://localhost:8000/api/v1/podcast/" \
  -H "Authorization: Bearer <your_token>"

# 只获取可播放的播客
curl -X GET "http://localhost:8000/api/v1/podcast/?status=ready" \
  -H "Authorization: Bearer <your_token>"

# 获取最近10篇草稿
curl -X GET "http://localhost:8000/api/v1/podcast/?status=draft&limit=10" \
  -H "Authorization: Bearer <your_token>"
```

---

## 完整工作流示例 (Complete Workflow)

### 场景1: 从聊天生成并播放播客

```bash
# Step 1: 登录
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@example.com","password":"password123"}' \
  | jq -r '.access_token')

# Step 2: 生成播客
EPISODE_ID=$(curl -X POST http://localhost:8000/api/v1/podcast/generate_from_chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "conversation_id": "conv_123456",
    "style": "lecture",
    "language": "zh",
    "speed": "normal"
  }' | jq -r '.episode.id')

# Step 3: 查看生成的播客
curl -X GET "http://localhost:8000/api/v1/podcast/$EPISODE_ID" \
  -H "Authorization: Bearer $TOKEN"

# Step 4: 标记为可播放
curl -X POST "http://localhost:8000/api/v1/podcast/$EPISODE_ID/ready" \
  -H "Authorization: Bearer $TOKEN"

# Step 5: 在前端使用 Web Speech API 播放 script_plain 内容
```

---

## 前端播放实现 (Frontend Playback)

### 使用 Web Speech API

```javascript
// 获取播客内容
const episode = await fetch(`/api/v1/podcast/${episodeId}`, {
  headers: { 'Authorization': `Bearer ${token}` }
}).then(res => res.json());

// 初始化语音合成
const synth = window.speechSynthesis;
const utterance = new SpeechSynthesisUtterance(episode.script_plain);

// 设置语音参数
utterance.lang = 'zh-CN';  // 中文
utterance.rate = 1.0;      // 语速 (0.1-10)
utterance.pitch = 1.0;     // 音调 (0-2)
utterance.volume = 1.0;    // 音量 (0-1)

// 选择语音（可选）
const voices = synth.getVoices();
const chineseVoice = voices.find(v => v.lang.includes('zh'));
if (chineseVoice) {
  utterance.voice = chineseVoice;
}

// 播放控制
function play() {
  synth.speak(utterance);
}

function pause() {
  synth.pause();
}

function resume() {
  synth.resume();
}

function stop() {
  synth.cancel();
}

// 监听事件
utterance.onstart = () => console.log('播放开始');
utterance.onend = () => console.log('播放结束');
utterance.onerror = (e) => console.error('播放错误:', e);
```

---

## Feature Flag配置

### 启用/禁用播客功能

在 `backed/config.py` 或 `.env` 文件中设置:

```python
# config.py
PODCAST_ENABLED = True  # 启用播客功能
PODCAST_ENABLED = False  # 禁用播客功能
```

或在 `.env` 文件中:
```
PODCAST_ENABLED=true
```

### 检查功能状态

```bash
curl -X GET http://localhost:8000/ | jq '.features.podcast_generation'
```

---

## 数据库表结构

### podcast_episode表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户ID |
| source_type | ENUM | 来源类型: chat/attempt/blog |
| source_ref_id | VARCHAR(100) | 来源记录ID |
| title | VARCHAR(500) | 标题 |
| script_md | TEXT | 播客稿Markdown |
| script_plain | TEXT | 播客稿纯文本（用于朗读） |
| duration_est_sec | INT | 估算时长（秒） |
| voice | VARCHAR(50) | 语音选择 |
| status | ENUM | 状态: draft/ready |
| create_time | DATETIME | 创建时间 |
| update_time | DATETIME | 更新时间 |

---

## 时长估算说明

播客时长根据文本长度和语速自动估算：

**中文:**
- slow: 180字/分钟
- normal: 240字/分钟
- fast: 300字/分钟

**英文:**
- slow: 120词/分钟
- normal: 160词/分钟
- fast: 200词/分钟

---

## 错误处理

### 常见错误码

| 状态码 | 错误 | 说明 | 解决方案 |
|--------|------|------|----------|
| 401 | Unauthorized | 未认证或token过期 | 重新登录获取新token |
| 403 | Forbidden | 播客功能未启用 | 检查PODCAST_ENABLED配置 |
| 404 | Not Found | 对话或播客不存在 | 检查conversation_id或episode_id |
| 500 | Internal Server Error | 服务器错误 | 查看服务器日志 |

### 错误响应示例

```json
{
  "detail": "No messages found for conversation_id: conv_invalid"
}
```

---

## 答辩演示建议

### 演示路径1: 完整流程演示
1. 展示聊天对话（提问RAG相关问题）
2. 调用 `/podcast/generate_from_chat` 生成播客
3. 展示生成的播客稿（Markdown和纯文本）
4. 在前端使用 Web Speech API 播放
5. 演示播放控制（播放/暂停/停止）
6. 展示语速调整效果

### 演示路径2: 多来源生成
1. 从聊天生成播客
2. 从错题记录生成播客
3. 从博客生成播客
4. 展示三种播客的不同风格和内容

### 演示路径3: Feature Flag控制
1. 展示 `PODCAST_ENABLED=True` 时功能正常
2. 设置 `PODCAST_ENABLED=False`
3. 调用API返回403 Forbidden
4. 说明可随时回滚功能

---

## 技术实现细节

### LLM输出规范化
所有LLM输出都经过 `normalize_llm_output()` 处理，确保返回纯字符串，避免dict/list导致的Pydantic验证错误。

### Markdown转纯文本
使用正则表达式移除Markdown标记：
- 移除标题标记 (#)
- 移除粗体/斜体标记 (** *)
- 移除链接标记 []()
- 移除代码标记 (`)
- 移除引用和列表标记

### 浏览器兼容性
Web Speech API 支持：
- Chrome/Edge: 完全支持
- Firefox: 部分支持
- Safari: 支持
- 移动浏览器: 大部分支持

---

## 故障排查

### 问题1: 播客生成失败

**原因**: 对话不存在或LLM服务异常

**解决方案**:
1. 检查conversation_id是否正确
2. 查看服务器日志中的错误信息
3. 验证OPENAI_API_KEY配置

### 问题2: 前端无法播放

**原因**: 浏览器不支持Web Speech API

**解决方案**:
1. 使用Chrome/Edge浏览器
2. 检查浏览器控制台错误
3. 确认script_plain内容不为空

### 问题3: 语音选择无效

**原因**: 系统没有安装对应语言的语音包

**解决方案**:
1. 检查 `speechSynthesis.getVoices()` 返回的语音列表
2. 在系统设置中安装中文语音包
3. 使用默认语音

---

## 性能优化建议

1. **批量生成**: 如果需要生成多个播客，建议间隔1-2秒避免API限流
2. **语速选择**:
   - `slow`: 适合初学者，生成时间较长
   - `normal`: 平衡选择
   - `fast`: 适合复习，生成时间较短
3. **缓存**: 相同conversation_id的重复请求会生成不同内容（每次都是新的生成）

---

## 文档版本

**版本**: 1.0
**最后更新**: 2026-01-11
**作者**: AI Teacher Team

---

## 联系与支持

如有问题，请查看:
- 服务器日志: `backed/logs/`
- API文档: http://localhost:8000/docs
- 数据库表: `podcast_episode`
