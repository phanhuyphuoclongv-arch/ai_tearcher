# 数据库快速开始指南

## 🚀 一键初始化（推荐）

### 方法一：使用完整SQL脚本

```bash
# 初始化所有表结构（包含18个表）
mysql -u root -p < database/init_complete.sql

# （可选）插入测试数据
mysql -u root -p ai_teacher < database/sample_data.sql
```

### 方法二：使用Python脚本

```bash
cd backed
python run_migration.py
```

## 📊 数据库结构

**数据库名称**: `ai_teacher`  
**字符集**: `utf8mb4`  
**排序规则**: `utf8mb4_unicode_ci`  
**表数量**: 18个

### 表分类

| 分类 | 表名 | 说明 |
|------|------|------|
| **用户与权限** | user | 用户表 |
| | user_course | 用户课程关联表 |
| **课程与学习** | course | 课程表 |
| | chapter | 章节表 |
| | learning_progress | 学习进度表 |
| | learning_progress_detail | 学习进度详细记录 |
| **知识库** | kb_document | 知识库文档表 |
| | document_chunk | 文档分块表 |
| **对话与问答** | chat_history | 对话记录表 |
| | question_bank | 题库表 |
| | quiz_attempt | 答题记录表 |
| | wrong_question_book | 错题本表 |
| **内容生成** | blog_post | 博客文章表 |
| | podcast_episode | 播客节目表 |
| | comic_generation | 漫画生成记录表 |
| | comic_template | 漫画模板表（含8个预设风格） |
| **学习管理** | study_notes | 学习笔记表 |
| | notification | 通知表 |

## 📝 测试数据

`sample_data.sql` 包含：
- 3个测试用户（admin/teacher/student）
- 6门示例课程
- 50+个章节
- 多个题库数据

## 🔧 配置

在 `backed/.env` 中配置：
```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ai_teacher
```

## 📚 详细文档

查看 [README.md](./README.md) 获取完整的数据库文档。

---

**快速开始时间**: < 1分钟  
**数据库版本**: v2.0.0
