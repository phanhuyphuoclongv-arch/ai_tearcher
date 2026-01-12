# AI智能助教系统 - Agentic RAG 升级版

## 版本信息
- **版本**: 2.0.0
- **升级日期**: 2026-01-11
- **核心特性**: 增强RAG + Agent工作流

---

## 🎯 核心升级内容

### 1. 增强RAG系统（6.5 + 6.3）
- ✅ **混合检索**: 向量检索 + BM25关键词检索
- ✅ **Rerank重排**: 对候选结果进行二次排序（规则/LLM打分）
- ✅ **引用生成**: 所有回答带引用（文档名+页码+片段）
- ✅ **抗注入防护**: 检测并过滤提示注入攻击

### 2. Agent工作流系统（7.2 + 6.6）
- ✅ **学习工作流**: 复习→出题→批改→诊断→推荐
- ✅ **状态机管理**: 可追踪、可恢复的工作流
- ✅ **学习画像**: 掌握度、薄弱点、信心度追踪
- ✅ **个性化推荐**: 基于学习进度的智能推荐

### 3. 评测脚手架
- ✅ **测试集**: 10+测试问题
- ✅ **评测指标**: Recall@K、Faithfulness、Latency
- ✅ **对比实验**: RAG关/开、Rerank关/开对比

---

## 📦 新增依赖

```txt
# Agentic RAG 依赖
langchain==0.3.0
langchain-community==0.3.0
langchain-core==0.3.0
langgraph==0.2.0
rank-bm25==0.2.2
sentence-transformers==3.0.0
chromadb==0.5.0
```

---

## 🚀 快速启动

### 步骤1: 安装依赖

```bash
cd C:\人工智能答辩项目\ai-teacher-main\backed

# 安装新增依赖（如果网络有问题，可以跳过，系统会降级使用基础功能）
pip install rank-bm25==0.2.2

# 或安装全部依赖
pip install -r requirements.txt
```

### 步骤2: 数据库迁移

```bash
# 执行数据库迁移（创建新表）
python run_migration.py
```

**输出示例**:
```
============================================================
[OK] All Agentic RAG tables created successfully!
============================================================
```

### 步骤3: 启动后端

```bash
# 方式1: 直接启动
python main.py

# 方式2: 使用uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**启动成功标志**:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 步骤4: 启动前端

```bash
cd C:\人工智能答辩项目\ai-teacher-main\front
npm run dev
```

**访问地址**: http://localhost:5173

---

## 🎬 演示路径（答辩必备）

### 场景1: 增强RAG问答（展示引用功能）

1. **登录系统**
   - 用户: `student@aiteacher.com`
   - 密码: `student123`

2. **进入聊天界面**
   - 点击"AI助教"

3. **提问并查看引用**
   ```
   问题: "请解释一下RAG是什么？"
   ```

4. **观察返回结果**
   - ✅ 回答内容
   - ✅ 引用列表（可展开）
     - 文档名称
     - 页码/段落
     - 引用片段
     - 相关性分数
   - ✅ 追踪信息（latency、检索步骤）

5. **对比实验**（可选）
   - 在请求中设置 `use_enhanced_rag: false`
   - 对比有无引用的差异

---

### 场景2: Agent学习工作流（完整流程）

#### 2.1 开始学习

**API调用**:
```bash
POST /api/v1/study/start
{
  "course_id": 1,
  "chapter_id": 1
}
```

**返回内容**:
```json
{
  "trace_id": "uuid-xxx",
  "state": "wait_answers",
  "progress": {
    "mastery_score": 0.65,
    "weak_concepts": ["向量检索", "BM25"],
    "confidence": 0.7
  },
  "keypoints": "本章节要点：...",
  "quiz": [
    {
      "question": "什么是RAG？",
      "type": "single_choice",
      "options": ["A", "B", "C", "D"],
      "difficulty": "easy"
    },
    // ... 5题，难度递进
  ]
}
```

#### 2.2 学生答题

前端展示：
1. 要点讲解（针对薄弱点强化）
2. 5道测验题（难度递进：easy→medium→hard）
3. 答题界面

#### 2.3 提交答案

**API调用**:
```bash
POST /api/v1/study/submit
{
  "trace_id": "uuid-xxx",
  "answers": ["A", "B", "C", "D", "答案文本"]
}
```

**返回内容**:
```json
{
  "grading_result": {
    "total_score": 80,
    "max_score": 100,
    "accuracy": 0.8,
    "results": [...]
  },
  "diagnosis": {
    "accuracy": 0.8,
    "weak_concepts": ["BM25算法"],
    "strong_points": ["向量检索", "RAG概念"],
    "suggestions": ["基础掌握良好，建议多做练习巩固"]
  },
  "progress_update": {
    "mastery_score": 0.72,  // 从0.65提升到0.72
    "weak_concepts": ["BM25算法"],
    "confidence": 0.75
  },
  "recommendation": {
    "recommendation": "可以尝试更难的题目",
    "reason": "当前掌握度72%，可以挑战难题巩固",
    "suggested_action": "practice_hard"
  },
  "trace": {
    "steps": [...],
    "total_time_ms": 3500
  }
}
```

#### 2.4 前端展示

1. **批改结果**
   - 总分：80/100
   - 正确率：80%
   - 每题详细反馈

2. **诊断报告**
   - 薄弱概念：BM25算法
   - 优势概念：向量检索、RAG概念
   - 学习建议

3. **进度更新**
   - 掌握度：65% → 72% ⬆️
   - 信心度：70% → 75% ⬆️

4. **下一步推荐**
   - "可以尝试更难的题目"
   - 或"进入下一章节"

---

## 📊 评测脚手架使用

### 运行评测

```bash
cd C:\人工智能答辩项目\ai-teacher-main\backed\evaluation
python rag_evaluation.py
```

### 评测输出

```
============================================================
RAG EVALUATION FRAMEWORK
============================================================

Experiment 1: Basic RAG (No Rerank)
============================================================
[1/10] Testing: 什么是RAG？...
  Latency: 850ms | Recall: 0.75
[2/10] Testing: 向量数据库的作用是什么？...
  Latency: 920ms | Recall: 0.80
...

Experiment 2: Enhanced RAG (With Rerank)
============================================================
[1/10] Testing: 什么是RAG？...
  Latency: 1200ms | Recall: 1.00
[2/10] Testing: 向量数据库的作用是什么？...
  Latency: 1150ms | Recall: 1.00
...

============================================================
COMPARISON RESULTS
============================================================

Basic RAG:
  Success Rate: 10/10
  Avg Latency: 880ms
  Avg Recall@K: 78%
  Avg Faithfulness: 90%
  Citation Rate: 90%

Enhanced RAG + Rerank:
  Success Rate: 10/10
  Avg Latency: 1180ms
  Avg Faithfulness: 100%
  Citation Rate: 100%

Results saved to: evaluation_results.json
```

### 关键指标说明

- **Recall@K**: 检索到的相关内容比例（关键词命中率）
- **Faithfulness**: 回答是否有引用支持（引用非空）
- **Latency**: 响应时间
- **Citation Rate**: 有引用的回答比例

---

## 🎛️ Feature Flags（功能开关）

在 `.env` 文件中配置：

```env
# 增强RAG功能开关
ENABLE_ENHANCED_RAG=True

# Agent工作流开关
ENABLE_AGENT_WORKFLOW=True

# BM25混合检索开关
ENABLE_BM25_SEARCH=True

# Rerank重排开关
ENABLE_RERANK=True
```

**快速回滚**:
- 设置 `ENABLE_ENHANCED_RAG=False` 可回退到基础RAG
- 设置 `ENABLE_AGENT_WORKFLOW=False` 可禁用Agent工作流

---

## 🗄️ 新增数据库表

```sql
-- 用户学习画像
user_profile (id, user_id, preferences, learning_style, difficulty_preference)

-- 学习进度和掌握度
learning_progress (id, user_id, course_id, chapter_id, mastery_score, weak_concepts, confidence)

-- 答题记录
quiz_attempt (id, user_id, question_id, user_answer, is_correct, score, feedback)

-- 文档切片（RAG检索）
document_chunk (id, doc_id, chunk_id, content, text_hash, page_start, page_end, section_title)
```

---

## 📡 新增API端点

### Chat API（增强版）
```
POST /api/v1/chat/
- 新增字段: use_enhanced_rag, citations, trace
```

### Study API（新增）
```
POST /api/v1/study/start          # 开始学习流程
POST /api/v1/study/submit         # 提交答案
GET  /api/v1/study/progress/{course_id}/{chapter_id}  # 获取进度
GET  /api/v1/study/workflow/{trace_id}  # 获取工作流状态
```

---

## 🐛 故障排查

### 问题1: 依赖安装失败
**解决方案**: 系统会自动降级使用基础功能，不影响核心功能

### 问题2: 数据库迁移失败
**解决方案**:
```bash
# 手动执行SQL
mysql -u root -p123456 ai_teacher < migrations/add_agentic_rag_tables.sql
```

### 问题3: BM25检索不工作
**原因**: rank-bm25未安装
**解决方案**: 系统会自动降级为纯向量检索

### 问题4: 端口8000被占用
**解决方案**:
```bash
# 查看占用进程
netstat -ano | findstr ":8000"

# 终止进程
python shutdown_all.py
```

---

## 📈 性能优化建议

1. **向量数据库**: 定期清理无用chunk
2. **BM25索引**: 按course_id分片构建
3. **Rerank**: 可配置top_k（默认20→5）
4. **缓存**: 可添加Redis缓存常见问题

---

## 🎓 答辩演示建议

### 必须展示的功能
1. ✅ **RAG引用**: 提问→看到引用→展开查看证据
2. ✅ **Agent工作流**: 完整流程（复习→出题→批改→诊断→推荐）
3. ✅ **评测对比**: 展示evaluation_results.json中的对比数据

### 加分项
1. **实时追踪**: 展示trace信息（每步耗时、检索步骤）
2. **学习画像**: 展示掌握度变化曲线
3. **Feature Flags**: 现场演示开关功能

### 讲解要点
1. **RAG工程化**: 混合检索、重排、引用、抗注入
2. **Agent设计**: 状态机、工具封装、可追踪
3. **评测体系**: Recall、Faithfulness、Latency对比

---

## 📞 联系方式

- **测试账号**:
  - 管理员: admin@aiteacher.com / admin123
  - 教师: teacher@aiteacher.com / teacher123
  - 学生: student@aiteacher.com / student123

- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

---

## 🎉 升级完成

系统已成功升级为 **Agentic RAG 智能助教 2.0**！

核心能力：
- ✅ 工程级RAG（混合检索+重排+引用）
- ✅ Agent工作流（复习→出题→批改→诊断）
- ✅ 学习画像（掌握度+薄弱点追踪）
- ✅ 评测体系（Recall+Faithfulness+Latency）

**祝答辩顺利！** 🎓
