# Creative Features Guide

本文档提供 Feature A (角色扮演学习)、Feature B (概念地图) 和 Feature C (资料发现) 的验证步骤、API测试和故障排除指南。

## 目录

- [功能概述](#功能概述)
- [后端API验证](#后端api验证)
- [前端验证步骤](#前端验证步骤)
- [5分钟演示脚本](#5分钟演示脚本)
- [故障排除](#故障排除)

---

## 功能概述

### Feature A: 角色扮演学习 (Roleplay Learning)

**功能描述**: 提供两种互动学习模式
- **教师追问模式** (teacher_followup): 苏格拉底式对话，引导学生深入思考
- **答辩模拟模式** (defense): 专业答辩，带评分反馈 (逻辑性、证据支持、技术深度、表达清晰)

**技术特点**:
- 集成 RAG 检索，提供引用来源
- 多轮对话管理 (可配置最大轮次)
- 实时评分反馈 (答辩模式)
- 会话总结和最终评价

### Feature B: 概念地图 (Concept Map)

**功能描述**: 可视化知识概念之间的关联关系
- 基于共现策略构建概念图谱
- 交互式图形展示 (ECharts)
- 点击节点查看详细信息
- 支持课程/章节范围限定

**技术特点**:
- 共现矩阵算法 (Cooccurrence Matrix)
- 内置关键词列表 (50+ 计算机科学概念)
- LLM 生成节点详情 (定义、误区、示例问题)
- 力导向图布局 (Force-directed Graph)
- 节点大小 = 出现频率，边粗细 = 共现强度

### Feature C: 资料发现 (Discover Sources)

**功能描述**: 智能推荐相关学习资料
- 基于查询关键词推荐资料
- 提供推荐理由 (规则式生成)
- 提取相关概念
- 生成学习建议

**技术特点**:
- 复用 EnhancedRAGService
- 数据库兜底机制
- 规则式推荐理由生成
- 无需额外依赖

---

## 后端API验证

### 前置条件

1. 确保后端服务运行在 `http://localhost:8000`
2. 获取有效的 JWT token (通过登录接口)
3. 确保数据库中有知识库文档数据

```bash
# 设置环境变量 (Windows PowerShell)
$TOKEN = "your_jwt_token_here"
$API_BASE = "http://localhost:8000/api/v1"
```

### 1. 角色扮演 - 开始会话 (POST /roleplay/start)

```bash
curl -X POST "$API_BASE/roleplay/start" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "teacher_followup",
    "topic": "RAG检索增强生成技术",
    "max_rounds": 4
  }'
```

**预期响应**:
```json
{
  "session": {
    "session_id": "uuid-string",
    "mode": "teacher_followup",
    "topic": "RAG检索增强生成技术",
    "round_index": 0,
    "max_rounds": 4,
    "is_done": 0
  },
  "assistant_message": "欢迎！让我们来讨论RAG技术...",
  "citations": [
    {
      "doc_id": 1,
      "source": "RAG技术文档.pdf",
      "page": 5,
      "snippet": "检索增强生成...",
      "score": 0.85
    }
  ],
  "trace_id": "uuid-string",
  "message": "角色扮演会话已开始"
}
```

### 2. 角色扮演 - 处理对话轮次 (POST /roleplay/turn)

```bash
curl -X POST "$API_BASE/roleplay/turn" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your-session-id",
    "user_message": "RAG技术的核心组件有哪些？"
  }'
```

**预期响应** (教师追问模式):
```json
{
  "session_id": "uuid-string",
  "round_index": 1,
  "max_rounds": 4,
  "is_done": false,
  "assistant_message": "很好的问题！你能先说说你对RAG的理解吗？",
  "citations": [...],
  "rubric": null,
  "trace_id": "uuid-string"
}
```

**预期响应** (答辩模式):
```json
{
  "session_id": "uuid-string",
  "round_index": 1,
  "max_rounds": 4,
  "is_done": false,
  "assistant_message": "你的回答展现了对RAG的基本理解...",
  "citations": [...],
  "rubric": {
    "logic": 4,
    "evidence": 3,
    "tech_depth": 4,
    "clarity": 5,
    "total": 16,
    "feedback": "逻辑清晰，但证据支持可以更充分..."
  },
  "trace_id": "uuid-string"
}
```

### 3. 角色扮演 - 结束会话 (POST /roleplay/end)

```bash
curl -X POST "$API_BASE/roleplay/end" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your-session-id"
  }'
```

**预期响应**:
```json
{
  "session_id": "uuid-string",
  "total_rounds": 3,
  "summary": "在本次对话中，学生展现了对RAG技术的良好理解...",
  "final_rubric": {
    "logic": 4,
    "evidence": 4,
    "tech_depth": 4,
    "clarity": 5,
    "total": 17,
    "feedback": "整体表现优秀，建议继续深入学习..."
  },
  "message": "角色扮演会话已结束"
}
```

### 4. 概念地图 - 重建地图 (POST /concept-map/rebuild)

```bash
curl -X POST "$API_BASE/concept-map/rebuild" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "course_id": null,
    "chapter_id": null,
    "max_nodes": 20,
    "strategy": "cooccur"
  }'
```

**预期响应**:
```json
{
  "nodes_count": 18,
  "edges_count": 45,
  "trace_id": "uuid-string",
  "message": "概念地图重建成功：18个节点，45条边"
}
```

### 5. 概念地图 - 获取地图 (GET /concept-map)

```bash
curl -X GET "$API_BASE/concept-map" \
  -H "Authorization: Bearer $TOKEN"
```

**预期响应**:
```json
{
  "nodes": [
    {
      "id": 1,
      "name": "算法",
      "frequency": 45,
      "importance": 0.95
    },
    {
      "id": 2,
      "name": "数据结构",
      "frequency": 38,
      "importance": 0.82
    }
  ],
  "edges": [
    {
      "source_id": 1,
      "target_id": 2,
      "weight": 0.85,
      "cooccur_count": 25
    }
  ],
  "trace_id": "uuid-string",
  "message": "获取概念地图成功"
}
```

### 6. 概念地图 - 获取节点详情 (GET /concept-map/node/{id})

```bash
curl -X GET "$API_BASE/concept-map/node/1" \
  -H "Authorization: Bearer $TOKEN"
```

**预期响应**:
```json
{
  "id": 1,
  "name": "算法",
  "definition": "算法是解决特定问题的一系列明确定义的步骤和规则",
  "misconceptions": [
    "误区：认为算法只是代码实现",
    "误区：忽视算法复杂度分析的重要性",
    "误区：认为所有问题都有最优算法"
  ],
  "example_questions": [
    "什么是算法？",
    "算法有哪些应用场景？",
    "如何评估算法的效率？"
  ],
  "citations": [
    {
      "doc_id": 1,
      "source": "算法导论.pdf",
      "page": 10,
      "snippet": "算法是计算机科学的核心...",
      "score": 0.92
    }
  ],
  "trace_id": "uuid-string",
  "message": "获取节点详情成功"
}
```

### 7. 资料发现 (GET /discover)

```bash
curl -X GET "$API_BASE/discover?query=RAG%E6%8A%80%E6%9C%AF&top_k=8" \
  -H "Authorization: Bearer $TOKEN"
```

**预期响应**:
```json
{
  "recommended": [
    {
      "doc_id": 1,
      "source": "RAG技术文档.pdf",
      "page": 5,
      "chunk_id": "chunk_123",
      "snippet": "检索增强生成（RAG）是一种结合检索和生成的技术...",
      "score": 0.92,
      "section_title": "RAG核心概念",
      "reason": "包含关键概念：rag, 检索, 生成",
      "rank": 1
    },
    {
      "doc_id": 2,
      "source": "深度学习基础.pdf",
      "page": 12,
      "snippet": "向量检索是RAG的关键技术之一...",
      "score": 0.78,
      "reason": "相关度较高的参考资料",
      "rank": 2
    }
  ],
  "related_concepts": [
    "rag",
    "检索",
    "生成",
    "向量",
    "embedding"
  ],
  "next_actions": [
    "深入阅读《RAG技术文档.pdf》相关章节",
    "尝试动手实践相关示例代码",
    "对比不同资料中的观点和方法",
    "在AI对话中提出具体问题以深入理解"
  ],
  "trace_id": "uuid-string",
  "message": "资料推荐成功"
}
```

---

## 前端验证步骤

### Feature A: 角色扮演学习

#### 步骤 1: 访问角色扮演页面

1. 启动前端服务: `cd front && npm run dev`
2. 访问 `http://localhost:5173`
3. 登录系统
4. 点击左侧菜单 "角色扮演"

#### 步骤 2: 开始新会话

1. 选择模式:
   - **教师追问**: 苏格拉底式对话
   - **答辩模拟**: 带评分反馈
2. 输入主题: 例如 "RAG检索增强生成技术"
3. 设置最大轮次: 默认 4 轮
4. 点击 "开始会话"

#### 步骤 3: 进行对话

1. 查看 AI 的首轮消息
2. 展开 "引用来源" 查看 RAG 检索结果
   - 来源文档名称
   - 页码
   - 相关度得分
   - 引用片段
3. 输入回答并发送
4. 观察 AI 的追问或评价

#### 步骤 4: 查看评分 (答辩模式)

1. 在答辩模式下，每轮回答后查看评分卡片:
   - 逻辑性 (0-5分)
   - 证据支持 (0-5分)
   - 技术深度 (0-5分)
   - 表达清晰 (0-5分)
   - 总分 (0-20分)
2. 阅读详细的评分反馈

#### 步骤 5: 结束会话

1. 点击 "结束会话" 按钮
2. 查看会话总结对话框:
   - 总结文本
   - 最终评分 (答辩模式)
3. 点击 "开始新会话" 可以重新开始

### Feature B: 概念地图

#### 步骤 1: 访问概念地图页面

1. 启动前端服务: `cd front && npm run dev`
2. 访问 `http://localhost:5173`
3. 登录系统
4. 点击左侧菜单 "概念地图"

#### 步骤 2: 查看现有地图或空状态

1. 如果数据库中已有概念地图数据:
   - 查看力导向图可视化
   - 观察节点大小 (代表出现频率)
   - 观察边的粗细 (代表共现强度)
   - 查看右上角图例说明
2. 如果没有数据:
   - 显示空状态提示
   - 点击 "创建概念地图" 按钮

#### 步骤 3: 重建概念地图

1. 点击页面右上角 "重建地图" 按钮
2. 在重建对话框中设置参数:
   - **课程范围**: 选择特定课程或全部课程
   - **章节范围**: 选择特定章节或全部章节
   - **最大节点数**: 使用滑块调整 (5-50个节点，默认20)
   - **构建策略**: 选择 "共现策略"
3. 点击 "开始重建" 按钮
4. 等待重建完成 (显示成功消息)
5. 查看新生成的概念地图

#### 步骤 4: 交互式图形操作

1. **缩放**: 使用鼠标滚轮放大/缩小图形
2. **拖拽**: 按住鼠标左键拖动整个图形
3. **移动节点**: 拖动单个节点查看关联关系
4. **悬停提示**: 将鼠标悬停在节点上查看:
   - 概念名称
   - 出现频率
5. **悬停边**: 将鼠标悬停在边上查看:
   - 共现次数
6. **高亮关联**: 点击节点时自动高亮相邻节点和连接边

#### 步骤 5: 查看节点详情

1. 点击任意概念节点
2. 右侧抽屉自动打开，显示节点详情:
   - **概念定义**: 蓝色背景框显示概念的详细定义
   - **常见误区**: 列表形式展示学习该概念时的常见误解
   - **示例问题**: 列表形式展示相关的练习问题
   - **引用来源**: 卡片形式展示相关文档引用
     - 来源文档名称
     - 相关度得分
     - 引用片段
     - 页码信息
3. 滚动查看完整详情
4. 关闭抽屉或点击其他节点查看不同概念

### Feature C: 资料发现

#### 步骤 1: 访问AI对话页面

1. 访问 `http://localhost:5173`
2. 登录系统
3. 点击左侧菜单 "AI对话"

#### 步骤 2: 进行对话

1. 输入问题: 例如 "什么是RAG技术？"
2. 发送消息并等待回复
3. 查看 AI 回复和引用来源

#### 步骤 3: 打开资料推荐

1. 点击页面右上角 "资料推荐" 按钮
2. 系统自动填充最后一条用户消息作为查询
3. 自动获取推荐资料

#### 步骤 4: 查看推荐结果

1. **推荐资料列表**:
   - 排名标识 (#1, #2, ...)
   - 来源文档名称
   - 相关度得分
   - 推荐理由 (黄色背景)
   - 引用片段
   - 页码和章节标题
2. **相关概念**: 标签形式展示
3. **学习建议**: 列表形式展示下一步行动

#### 步骤 5: 搜索其他资料

1. 在搜索框中输入新的关键词
2. 点击搜索按钮
3. 查看新的推荐结果

---

## 5分钟演示脚本

### 演示场景: RAG技术学习

#### 第1分钟: Feature A - 角色扮演学习

1. **操作**: 访问角色扮演页面，选择"答辩模拟"模式
2. **输入**: 主题 "RAG检索增强生成技术"，最大轮次 3
3. **展示**:
   - AI 的专业答辩问题
   - 引用来源展示 (展开查看)
4. **输入**: 简短回答一个问题
5. **展示**: 评分卡片 (逻辑性、证据支持、技术深度、表达清晰 + 总分)
6. **说明**: "答辩模式提供实时评分反馈，帮助学生了解答题质量"

#### 第2分钟: Feature B - 概念地图

1. **操作**: 访问概念地图页面
2. **展示**:
   - 力导向图可视化
   - 节点大小代表出现频率
   - 边的粗细代表共现强度
3. **操作**: 点击"重建地图"按钮
4. **设置**: 最大节点数 15，策略选择"共现策略"
5. **展示**: 重建后的新概念地图
6. **说明**: "概念地图基于共现算法，自动发现知识概念之间的关联"

#### 第3分钟: Feature B - 节点详情

1. **操作**: 点击图中的"RAG"节点
2. **展示**: 右侧抽屉打开，显示详细信息:
   - 概念定义 (蓝色背景框)
   - 常见误区 (列表)
   - 示例问题 (列表)
   - 引用来源 (卡片形式，带相关度得分)
3. **操作**: 点击另一个节点如"向量"
4. **展示**: 查看不同概念的详情
5. **说明**: "节点详情由LLM生成，提供深入的概念解释和学习建议"

#### 第4分钟: Feature C - 资料发现

1. **操作**: 访问AI对话页面
2. **输入**: "RAG技术的核心组件有哪些？"
3. **操作**: 点击"资料推荐"按钮
4. **展示**:
   - 推荐资料列表 (带排名和推荐理由)
   - 相关概念标签
   - 学习建议列表
5. **操作**: 在搜索框中输入 "向量数据库"
6. **展示**: 新的推荐结果
7. **说明**: "资料发现功能智能推荐相关学习资料，提供个性化学习路径"

#### 第5分钟: 综合展示与总结

1. **快速切换**: 在三个功能页面之间快速切换
2. **总结**:
   - **Feature A (角色扮演)**: 两种互动学习模式，苏格拉底式对话和答辩模拟，带RAG引用和实时评分
   - **Feature B (概念地图)**: 可视化知识图谱，基于共现算法自动构建，点击节点查看LLM生成的详细解释
   - **Feature C (资料发现)**: 智能资料推荐，带推荐理由和学习建议，帮助学生找到最相关的学习材料
3. **核心价值**: 三个功能都集成了RAG检索，提供可追溯的知识来源，形成完整的AI辅助学习生态系统

---

## 故障排除

### 问题 1: 后端API返回 403 "功能未启用"

**原因**: Feature flag 未启用

**解决方案**:
```python
# backed/config.py
ROLEPLAY_ENABLED: bool = True
DISCOVER_ENABLED: bool = True
```

重启后端服务。

### 问题 2: 前端菜单中没有"角色扮演"选项

**原因**: 路由或菜单配置问题

**检查清单**:
1. 确认 `front/src/router/index.js` 中已注册 `/roleplay` 路由
2. 确认 `front/src/views/Layout.vue` 中已添加菜单项
3. 确认 `front/src/views/Roleplay.vue` 文件存在
4. 清除浏览器缓存并刷新

### 问题 3: 角色扮演会话无法开始

**可能原因**:
1. 主题为空
2. 后端服务未运行
3. Token 过期

**解决方案**:
1. 确保输入了主题
2. 检查后端服务状态: `http://localhost:8000/health`
3. 重新登录获取新 token
4. 查看浏览器控制台错误信息

### 问题 4: 资料推荐返回空结果

**可能原因**:
1. 数据库中没有知识库文档
2. 查询关键词不匹配
3. RAG 服务异常

**解决方案**:
1. 检查数据库 `document_chunks` 表是否有数据
2. 尝试更通用的关键词
3. 查看后端日志排查 RAG 服务问题
4. 确认向量数据库服务正常运行

### 问题 5: 引用来源不显示

**可能原因**:
1. RAG 检索未返回结果
2. 前端渲染问题

**解决方案**:
1. 检查后端响应中是否包含 `citations` 字段
2. 确认 `citations` 数组不为空
3. 查看浏览器控制台是否有 JavaScript 错误
4. 尝试点击"引用来源"标题展开

### 问题 6: 评分卡片不显示 (答辩模式)

**可能原因**:
1. 模式选择错误 (选择了教师追问模式)
2. 后端未返回 rubric 数据
3. JSON 解析失败

**解决方案**:
1. 确认选择的是"答辩模拟"模式
2. 检查后端响应中是否包含 `rubric` 字段
3. 查看后端日志，确认 LLM 返回了有效的 JSON 格式评分
4. 如果 JSON 解析失败，后端会使用默认评分

### 问题 7: 前端显示 "无法连接到服务器"

**解决方案**:
1. 确认后端服务运行在 `http://localhost:8000`
2. 检查 CORS 配置:
   ```python
   # backed/config.py
   CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
   ```
3. 确认前端 API_BASE 配置正确:
   ```javascript
   // front/src/views/Chat.vue
   const API_BASE = 'http://localhost:8000/api/v1'
   ```

### 问题 8: 数据库连接失败

**解决方案**:
1. 确认 MySQL 服务运行
2. 检查数据库配置:
   ```python
   # backed/config.py
   DATABASE_URL: str = "mysql+pymysql://root:123456@localhost:3306/ai_teacher"
   ```
3. 运行数据库迁移脚本:
   ```bash
   cd backed
   python add_creative_features_tables.py
   ```

### 问题 9: 概念地图页面显示空状态

**可能原因**:
1. 数据库中没有概念地图数据
2. 数据库中没有知识库文档
3. 概念地图表未创建

**解决方案**:
1. 检查数据库 `concept_nodes` 和 `concept_edges` 表是否存在
2. 确认 `document_chunks` 表中有数据
3. 运行数据库迁移脚本创建表:
   ```bash
   cd backed
   python add_creative_features_tables.py
   ```
4. 点击"创建概念地图"按钮重建地图

### 问题 10: 概念地图重建失败

**可能原因**:
1. 知识库文档数量不足
2. 文档中没有匹配的关键词
3. LLM 服务异常
4. 数据库写入失败

**解决方案**:
1. 确保至少上传了 5 个以上的知识库文档
2. 检查文档内容是否包含计算机科学相关概念
3. 查看后端日志排查具体错误
4. 尝试减少最大节点数 (如设置为 10)
5. 确认 LLM API 配置正确且有足够的配额

### 问题 11: ECharts 图形不显示

**可能原因**:
1. ECharts 依赖未安装
2. 图表容器高度为 0
3. 数据格式错误
4. JavaScript 错误

**解决方案**:
1. 确认 ECharts 已安装:
   ```bash
   cd front
   npm list echarts
   ```
   如果未安装，运行: `npm install echarts`
2. 检查浏览器控制台是否有错误信息
3. 尝试刷新页面
4. 检查后端返回的节点和边数据格式是否正确
5. 确认图表容器有足够的高度 (至少 600px)

### 问题 12: 点击节点后抽屉不打开

**可能原因**:
1. 节点点击事件未绑定
2. 节点 ID 不正确
3. 后端 API 返回 404

**解决方案**:
1. 检查浏览器控制台是否有 JavaScript 错误
2. 确认点击的是节点而不是边或空白区域
3. 查看网络请求，确认 `/concept-map/node/{id}` 请求成功
4. 检查后端日志，确认节点 ID 存在于数据库中

### 问题 13: 节点详情内容不完整

**可能原因**:
1. LLM 生成失败
2. JSON 解析失败
3. RAG 检索未返回结果

**解决方案**:
1. 查看后端日志，确认 LLM 调用是否成功
2. 检查 LLM 返回的 JSON 格式是否正确
3. 如果 LLM 失败，系统会使用默认内容
4. 确认知识库中有与该概念相关的文档
5. 尝试点击其他节点查看是否是个别节点的问题

### 问题 14: 前端菜单中没有"概念地图"选项

**原因**: 路由或菜单配置问题

**检查清单**:
1. 确认 `front/src/router/index.js` 中已注册 `/concept-map` 路由
2. 确认 `front/src/views/Layout.vue` 中已添加菜单项
3. 确认 `front/src/views/ConceptMap.vue` 文件存在
4. 清除浏览器缓存并刷新

---

## 技术架构说明

### Feature A: 角色扮演学习

**后端架构**:
- `backed/models/__init__.py`: RoleplaySession, RoleplayTurn 数据模型
- `backed/schemas/roleplay.py`: Pydantic 请求/响应模型
- `backed/services/roleplay_service.py`: 核心业务逻辑
  - RAG 检索集成
  - LLM 生成 (教师追问/答辩评价)
  - 会话状态管理
- `backed/routers/roleplay.py`: FastAPI 路由
  - POST /roleplay/start
  - POST /roleplay/turn
  - POST /roleplay/end

**前端架构**:
- `front/src/views/Roleplay.vue`: 主页面组件
  - 模式选择表单
  - 聊天消息区域
  - 引用来源展示
  - 评分卡片 (答辩模式)
  - 会话总结对话框

### Feature B: 概念地图

**后端架构**:
- `backed/models/__init__.py`: ConceptNode, ConceptEdge 数据模型
- `backed/schemas/concept_map.py`: Pydantic 请求/响应模型
- `backed/services/concept_map_service.py`: 核心业务逻辑
  - 共现矩阵算法 (Cooccurrence Matrix)
  - 内置关键词列表 (50+ 计算机科学概念)
  - 概念提取和频率统计
  - LLM 生成节点详情 (定义、误区、示例问题)
  - RAG 检索集成
- `backed/routers/concept_map.py`: FastAPI 路由
  - POST /concept-map/rebuild
  - GET /concept-map
  - GET /concept-map/node/{id}

**前端架构**:
- `front/src/views/ConceptMap.vue`: 主页面组件 (627行)
  - ECharts 力导向图可视化
  - 重建对话框 (课程/章节/节点数/策略选择)
  - 节点详情抽屉 (定义、误区、示例问题、引用来源)
  - 交互式图形操作 (缩放、拖拽、点击)
  - 颜色编码 (重要性: 红色>蓝色>绿色)

### Feature C: 资料发现

**后端架构**:
- `backed/services/discover_service.py`: 核心业务逻辑
  - 复用 EnhancedRAGService
  - 规则式推荐理由生成
  - 相关概念提取
  - 学习建议生成
- `backed/routers/discover.py`: FastAPI 路由
  - GET /discover

**前端架构**:
- `front/src/views/Chat.vue`: 集成资料推荐 drawer
  - 搜索输入框
  - 推荐资料列表
  - 相关概念标签
  - 学习建议列表

---

## 附录: 完整文件清单

### 后端文件

**Feature A**:
- `backed/models/__init__.py` (新增 RoleplaySession, RoleplayTurn)
- `backed/schemas/roleplay.py` (新建)
- `backed/services/roleplay_service.py` (新建)
- `backed/routers/roleplay.py` (新建)
- `backed/add_creative_features_tables.py` (数据库迁移脚本)

**Feature B**:
- `backed/models/__init__.py` (新增 ConceptNode, ConceptEdge)
- `backed/schemas/concept_map.py` (新建, 90行)
- `backed/services/concept_map_service.py` (新建, 350行)
- `backed/routers/concept_map.py` (新建, 140行)
- `backed/add_creative_features_tables.py` (数据库迁移脚本)

**Feature C**:
- `backed/services/discover_service.py` (新建)
- `backed/routers/discover.py` (新建)

**配置**:
- `backed/config.py` (新增 ROLEPLAY_ENABLED, DISCOVER_ENABLED, CONCEPT_MAP_ENABLED)
- `backed/main.py` (注册 roleplay, discover, concept_map 路由)

### 前端文件

**Feature A**:
- `front/src/views/Roleplay.vue` (新建, 865行)
- `front/src/router/index.js` (新增 /roleplay 路由)
- `front/src/views/Layout.vue` (新增菜单项)
- `front/src/api/index.js` (新增 startRoleplay, turnRoleplay, endRoleplay)

**Feature B**:
- `front/src/views/ConceptMap.vue` (新建, 627行)
- `front/src/router/index.js` (新增 /concept-map 路由)
- `front/src/views/Layout.vue` (新增菜单项)
- `front/src/api/index.js` (新增 rebuildConceptMap, getConceptMap, getNodeDetail)
- `front/package.json` (新增 echarts 依赖)

**Feature C**:
- `front/src/views/Chat.vue` (新增资料推荐 drawer, ~200行新增代码)
- `front/src/api/index.js` (新增 discoverSources)

---

## 联系与反馈

如有问题或建议，请联系开发团队或提交 Issue。

**文档版本**: 1.0
**最后更新**: 2026-01-11
