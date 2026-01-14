"""
生成演示数据脚本
用于管理员智能体系统的演示
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import (
    User, UserRole, Course, Chapter, ChatHistory,
    BlogPost, PodcastEpisode, QuizAttempt, LearningProgress,
    UserCourse, KBDocument, QuestionBank
)
from passlib.context import CryptContext
import uuid

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 中文名字库
FIRST_NAMES = ["张", "李", "王", "刘", "陈", "杨", "黄", "赵", "周", "吴", "徐", "孙", "马", "朱", "胡"]
LAST_NAMES = ["伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋", "勇", "艳", "杰", "娟", "涛",
              "明", "超", "秀英", "华", "平", "刚", "桂英", "文", "云", "建华", "建国", "建军", "志强"]

# 课程主题
COURSE_TOPICS = [
    ("机器学习基础", "人工智能", "beginner"),
    ("深度学习入门", "人工智能", "intermediate"),
    ("Python编程", "编程语言", "beginner"),
    ("数据结构与算法", "计算机基础", "intermediate"),
    ("自然语言处理", "人工智能", "advanced"),
    ("计算机视觉", "人工智能", "advanced"),
    ("数据库原理", "计算机基础", "intermediate"),
    ("Web开发实战", "软件开发", "intermediate"),
]

# 问题模板
QUESTION_TEMPLATES = [
    "什么是{}？",
    "请解释一下{}的概念",
    "{}和{}有什么区别？",
    "如何实现{}？",
    "{}的应用场景有哪些？",
    "{}的优缺点是什么？",
    "请举例说明{}",
    "{}的工作原理是什么？",
]

# AI概念词汇
AI_CONCEPTS = [
    "神经网络", "反向传播", "梯度下降", "损失函数", "激活函数",
    "卷积神经网络", "循环神经网络", "Transformer", "注意力机制",
    "过拟合", "正则化", "Dropout", "批归一化", "学习率",
    "监督学习", "无监督学习", "强化学习", "迁移学习", "自监督学习",
    "词嵌入", "BERT", "GPT", "大语言模型", "RAG检索增强生成"
]


def generate_random_name():
    """生成随机中文名"""
    return random.choice(FIRST_NAMES) + random.choice(LAST_NAMES)


def generate_random_email(name_index):
    """生成随机邮箱"""
    domains = ["qq.com", "163.com", "gmail.com", "outlook.com", "edu.cn"]
    return f"user{name_index}@{random.choice(domains)}"


def generate_random_date(days_ago_max=30):
    """生成随机日期（最近N天内）"""
    days_ago = random.randint(0, days_ago_max)
    hours_ago = random.randint(0, 23)
    minutes_ago = random.randint(0, 59)
    return datetime.now() - timedelta(days=days_ago, hours=hours_ago, minutes=minutes_ago)


def generate_question():
    """生成随机问题"""
    template = random.choice(QUESTION_TEMPLATES)
    if "{}" in template and template.count("{}") == 2:
        concepts = random.sample(AI_CONCEPTS, 2)
        return template.format(concepts[0], concepts[1])
    elif "{}" in template:
        return template.format(random.choice(AI_CONCEPTS))
    return template


def generate_answer(question):
    """生成模拟回答"""
    answers = [
        f"关于您的问题，{question[:20]}...\n\n这是一个很好的问题。让我为您详细解释：\n\n1. 首先，我们需要理解基本概念...\n2. 其次，在实际应用中...\n3. 最后，总结一下要点...\n\n希望这个解答对您有帮助！",
        f"您问的是关于{random.choice(AI_CONCEPTS)}的问题。\n\n简单来说，这个概念在机器学习中非常重要。它的核心思想是...\n\n如果您还有其他问题，欢迎继续提问！",
        f"这是一个经典的问题。让我从以下几个方面来回答：\n\n**定义**：...\n**原理**：...\n**应用**：...\n\n参考资料：《深度学习》第X章",
    ]
    return random.choice(answers)


def create_demo_users(db: Session, count: int = 50):
    """创建演示用户"""
    print(f"创建 {count} 个演示用户...")
    users = []

    # 获取已存在的用户
    existing_users = db.query(User).all()
    existing_emails = {u.email for u in existing_users}
    users.extend(existing_users)

    if len(existing_users) >= count:
        print(f"[OK] 已有 {len(existing_users)} 个用户，跳过创建")
        return existing_users

    # 确保有管理员账户
    admin = db.query(User).filter(User.role == UserRole.admin).first()
    if not admin:
        admin = User(
            email="admin@demo.com",
            password=pwd_context.hash("admin123"),
            username="系统管理员",
            role=UserRole.admin,
            status=1,
            create_time=datetime.now() - timedelta(days=60)
        )
        db.add(admin)
        existing_emails.add("admin@demo.com")

    # 创建教师
    for i in range(3):
        email = f"teacher{i+1}@demo.com"
        if email not in existing_emails:
            teacher = User(
                email=email,
                password=pwd_context.hash("teacher123"),
                username=f"{generate_random_name()}老师",
                role=UserRole.teacher,
                status=1,
                create_time=generate_random_date(60),
                last_login_time=generate_random_date(7)
            )
            db.add(teacher)
            existing_emails.add(email)

    # 创建学生
    created_count = 0
    for i in range(count * 2):  # 多尝试一些以确保创建足够数量
        if created_count >= count - 4:
            break
        email = generate_random_email(i)
        if email not in existing_emails:
            user = User(
                email=email,
                password=pwd_context.hash("student123"),
                username=generate_random_name(),
                role=UserRole.student,
                status=1 if random.random() > 0.05 else 0,
                create_time=generate_random_date(30),
                last_login_time=generate_random_date(7) if random.random() > 0.2 else None
            )
            db.add(user)
            existing_emails.add(email)
            created_count += 1

    db.commit()

    # 重新获取所有用户
    users = db.query(User).all()
    print(f"[OK] 现有 {len(users)} 个用户")
    return users


def create_demo_courses(db: Session, teachers: list):
    """创建演示课程"""
    print("创建演示课程...")
    courses = []

    for title, category, level in COURSE_TOPICS:
        course = Course(
            title=title,
            description=f"这是一门关于{title}的课程，适合{level}级别的学习者。",
            teacher_id=random.choice(teachers).id,
            category=category,
            level=level,
            status=1,
            student_count=random.randint(10, 200),
            view_count=random.randint(100, 5000),
            create_time=generate_random_date(60)
        )
        db.add(course)
        courses.append(course)

    db.commit()
    print(f"[OK] 创建了 {len(courses)} 门课程")
    return courses


def create_demo_chat_history(db: Session, users: list, courses: list, count: int = 500):
    """创建演示对话记录"""
    print(f"创建 {count} 条对话记录...")

    for i in range(count):
        user = random.choice(users)
        course = random.choice(courses) if random.random() > 0.3 else None
        question = generate_question()
        answer = generate_answer(question)

        chat = ChatHistory(
            user_id=user.id,
            session_id=str(uuid.uuid4())[:8],
            conversation_id=str(uuid.uuid4()),
            role='user',
            question=question,
            answer=answer,
            course_id=course.id if course else None,
            tokens_used=random.randint(100, 2000),
            response_time=random.randint(500, 5000),
            create_time=generate_random_date(14)
        )
        db.add(chat)

        if i % 100 == 0:
            db.commit()

    db.commit()
    print(f"[OK] 创建了 {count} 条对话记录")


def create_demo_blogs(db: Session, users: list, count: int = 80):
    """创建演示博客"""
    print(f"创建 {count} 篇博客...")

    blog_titles = [
        "深度学习入门指南", "神经网络原理详解", "Python机器学习实战",
        "Transformer架构解析", "BERT模型应用", "GPT原理与实践",
        "卷积神经网络详解", "循环神经网络入门", "注意力机制原理",
        "强化学习基础", "自然语言处理入门", "计算机视觉实战"
    ]

    for i in range(count):
        user = random.choice(users)
        title = random.choice(blog_titles) + f" - 第{random.randint(1,10)}篇"

        blog = BlogPost(
            user_id=user.id,
            source_type='chat',
            blog_type='study_notes',
            title=title,
            status='published' if random.random() > 0.3 else 'draft',
            content_md=f"# {title}\n\n这是一篇关于{title}的学习笔记...\n\n## 核心概念\n\n...\n\n## 总结\n\n...",
            create_time=generate_random_date(14)
        )
        db.add(blog)

    db.commit()
    print(f"[OK] 创建了 {count} 篇博客")


def create_demo_podcasts(db: Session, users: list, count: int = 30):
    """创建演示播客"""
    print(f"创建 {count} 个播客...")

    for i in range(count):
        user = random.choice(users)
        title = f"AI学习播客 - 第{i+1}期"

        podcast = PodcastEpisode(
            user_id=user.id,
            source_type='chat',
            title=title,
            script_md=f"# {title}\n\n欢迎收听本期播客...",
            script_plain=f"欢迎收听{title}，今天我们来聊聊...",
            duration_est_sec=random.randint(300, 1800),
            voice='zh-CN-XiaoxiaoNeural',
            status='ready' if random.random() > 0.4 else 'draft',
            create_time=generate_random_date(14)
        )
        db.add(podcast)

    db.commit()
    print(f"[OK] 创建了 {count} 个播客")


def create_demo_quiz_attempts(db: Session, users: list, courses: list, count: int = 300):
    """创建演示答题记录"""
    print(f"创建 {count} 条答题记录...")

    for i in range(count):
        user = random.choice(users)
        course = random.choice(courses)
        is_correct = random.choice([0, 1, 1, 1])  # 75%正确率

        attempt = QuizAttempt(
            user_id=user.id,
            generated_question=generate_question(),
            user_answer="用户的答案...",
            correct_answer="正确答案...",
            is_correct=is_correct,
            score=100.0 if is_correct else random.uniform(0, 60),
            feedback="回答正确！" if is_correct else "需要再复习一下这个知识点。",
            time_spent=random.randint(30, 300),
            course_id=course.id,
            create_time=generate_random_date(14)
        )
        db.add(attempt)

        if i % 100 == 0:
            db.commit()

    db.commit()
    print(f"[OK] 创建了 {count} 条答题记录")


def main():
    """主函数"""
    print("=" * 50)
    print("开始生成演示数据...")
    print("=" * 50)

    db = SessionLocal()

    try:
        # 创建用户
        users = create_demo_users(db, count=50)

        # 获取教师用户
        teachers = [u for u in users if u.role == UserRole.teacher]
        students = [u for u in users if u.role == UserRole.student]

        # 创建课程
        courses = create_demo_courses(db, teachers)

        # 创建对话记录
        create_demo_chat_history(db, students, courses, count=500)

        # 创建博客
        create_demo_blogs(db, students, count=80)

        # 创建播客
        create_demo_podcasts(db, students, count=30)

        # 创建答题记录
        create_demo_quiz_attempts(db, students, courses, count=300)

        print("=" * 50)
        print("[OK] 演示数据生成完成！")
        print("=" * 50)

        # 统计信息
        print("\n数据统计：")
        print(f"  - 用户总数: {db.query(User).count()}")
        print(f"  - 课程总数: {db.query(Course).count()}")
        print(f"  - 对话记录: {db.query(ChatHistory).count()}")
        print(f"  - 博客文章: {db.query(BlogPost).count()}")
        print(f"  - 播客节目: {db.query(PodcastEpisode).count()}")
        print(f"  - 答题记录: {db.query(QuizAttempt).count()}")

    except Exception as e:
        print(f"错误: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
