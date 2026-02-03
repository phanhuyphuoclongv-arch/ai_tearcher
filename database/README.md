# 数据库初始化指南

## 📋 文件说明

### 主要文件

| 文件名 | 说明 | 用途 |
|--------|------|------|
| `init_complete.sql` | **完整初始化脚本** | 包含所有表结构定义，推荐使用 |
| `sample_data.sql` | 测试数据脚本 | 插入示例课程、章节等测试数据 |

### 原始文件（已整合）

| 文件名 | 说明 | 状态 |
|--------|------|------|
| `init.sql` | 基础表结构 | ✅ 已整合到 init_complete.sql |
| `add_new_features.sql` | 新功能表（学习进度、错题本、笔记等） | ✅ 已整合到 init_complete.sql |
| `create_comic_tables.sql` | 漫画生成功能表 | ✅ 已整合到 init_complete.sql |
| `update.sql` | 测试数据 | ✅ 已重命名为 sample_data.sql |

### 辅助脚本

| 文件名 | 说明 | 用途 |
|--------|------|------|
| `create_comic_tables.py` | Python脚本 | 创建漫画表（可选） |
| `fix_user_course_table.py` | Python脚本 | 修复用户课程表（可选） |
| `insert_comic_templates.py` | Python脚本 | 插入漫画模板（可选） |

## 🚀 快速开始

### 方式一：完整初始化（推荐）

```bash
# 1. 创建数据库并初始化所有表
mysql -u root -p < database/init_complete.sql

# 2. （可选）插入测试数据
mysql -u root -p ai_teacher < database/sample_data.sql
```

### 方式二：使用Python脚本

```bash
cd backed

# 运行数据库迁移脚本
python run_migration.py
```

## 📊 数据库结构

### 核心表（18个）

#### 1. 用户与权限
- `user` - 用户表
- `user_course` - 用户课程关联表

#### 2. 课程与学习
- `course` - 课程表
- `chapter` - 章节表
- `learning_progress` - 学习进度表
- `learning_progress_detail` - 学习进度详细记录

#### 3. 知识库
- `kb_document` - 知识库文档表
- `document_chunk` - 文档分块表

#### 4. 对话与问答
- `chat_history` - 对话记录表
- `question_bank` - 题库表
- `quiz_attempt` - 答题记录表
- `wrong_question_book` - 错题本表

#### 5. 内容生成
- `blog_post` - 博客文章表
- `podcast_episode` - 播客节目表
- `comic_generation` - 漫画生成记录表
- `comic_template` - 漫画模板表

#### 6. 学习管理
- `study_notes` - 学习笔记表
- `notification` - 通知表

## 📝 表结构详解

### 用户表 (user)
```sql
- id: 用户ID
- email: 邮箱（唯一）
- password: 密码（bcrypt加密）
- username: 用户名
- role: 角色（student/teacher/admin）
- avatar: 头像URL
- phone: 手机号
- status: 状态（0-禁用 1-启用）
- last_login_time: 最后登录时间
- create_time: 创建时间
- update_time: 更新时间
```

### 课程表 (course)
```sql
- id: 课程ID
- title: 课程标题
- description: 课程描述
- cover_image: 封面图片
- teacher_id: 教师ID
- category: 分类
- level: 难度（beginner/intermediate/advanced）
- status: 状态（0-下架 1-上架）
- student_count: 学生数
- view_count: 浏览量
- create_time: 创建时间
- update_time: 更新时间
```

### 知识库文档表 (kb_document)
```sql
- id: 文档ID
- course_id: 关联课程ID
- title: 文档标题
- file_path: 文件路径
- file_type: 文件类型（pdf/docx/txt）
- file_size: 文件大小
- status: 处理状态（pending/processing/completed/failed）
- chunk_count: 分块数量
- upload_user_id: 上传用户ID
- create_time: 创建时间
- update_time: 更新时间
```

### 漫画生成记录表 (comic_generation)
```sql
- id: 主键ID
- user_id: 用户ID
- knowledge_point: 知识点
- style: 漫画风格
- panel_count: 漫画格数
- target_audience: 目标受众
- title: 漫画标题
- script_json: 分镜脚本JSON
- image_urls: 漫画图片URL列表
- final_image_url: 合成后的完整漫画URL
- status: 生成状态
- error_message: 错误信息
- create_time: 创建时间
- update_time: 更新时间
```

### 错题本表 (wrong_question_book)
```sql
- id: 主键ID
- user_id: 用户ID
- question_id: 题目ID
- wrong_answer: 错误答案
- is_mastered: 是否已掌握
- wrong_count: 错误次数
- last_practice_time: 最后练习时间
- note: 笔记
- create_time: 创建时间
- update_time: 更新时间
```

## 🔧 数据库配置

### MySQL配置要求
- **版本**: MySQL 8.0+
- **字符集**: utf8mb4
- **排序规则**: utf8mb4_unicode_ci
- **存储引擎**: InnoDB

### 环境变量配置
在 `backed/.env` 文件中配置：
```env
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ai_teacher
```

## 📦 测试数据说明

`sample_data.sql` 包含以下测试数据：

### 用户数据
- 管理员账号：admin@example.com / admin123
- 教师账号：teacher@example.com / teacher123
- 学生账号：student@example.com / student123

### 课程数据
- Python编程基础
- 数据结构与算法
- Web前端开发
- 机器学习入门
- 数据库原理与应用
- Linux系统管理

### 章节数据
每门课程包含多个章节和小节，共计50+个章节

### 题库数据
包含选择题、判断题、编程题等多种题型

## 🔄 数据库迁移

### 使用Alembic进行迁移

```bash
cd backed

# 初始化迁移
alembic init alembic

# 生成迁移脚本
alembic revision --autogenerate -m "Initial migration"

# 执行迁移
alembic upgrade head
```

### 使用Python脚本

```bash
cd backed

# 运行迁移脚本
python run_migration.py
```

## 🛠️ 常见问题

### 1. 字符集问题
如果遇到中文乱码，确保：
```sql
-- 检查数据库字符集
SHOW CREATE DATABASE ai_teacher;

-- 修改数据库字符集
ALTER DATABASE ai_teacher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 外键约束错误
如果删除数据时遇到外键约束错误：
```sql
-- 临时禁用外键检查
SET FOREIGN_KEY_CHECKS=0;

-- 执行删除操作
DELETE FROM table_name WHERE ...;

-- 重新启用外键检查
SET FOREIGN_KEY_CHECKS=1;
```

### 3. 表已存在
如果表已存在，可以：
```sql
-- 删除所有表（谨慎使用）
DROP DATABASE ai_teacher;
CREATE DATABASE ai_teacher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 然后重新导入
mysql -u root -p ai_teacher < database/init_complete.sql
```

### 4. 权限问题
确保MySQL用户有足够的权限：
```sql
-- 授予权限
GRANT ALL PRIVILEGES ON ai_teacher.* TO 'your_user'@'localhost';
FLUSH PRIVILEGES;
```

## 📚 参考资料

- [MySQL官方文档](https://dev.mysql.com/doc/)
- [SQLAlchemy文档](https://docs.sqlalchemy.org/)
- [Alembic文档](https://alembic.sqlalchemy.org/)

## 🔗 相关文档

- [项目README](../README.md)
- [部署指南](../部署指南.md)
- [后端配置说明](../backed/config.py)

---

**最后更新**: 2024-02-03
**数据库版本**: v2.0.0
