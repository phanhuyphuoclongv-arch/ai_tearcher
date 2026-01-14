"""
管理员智能体服务
支持自然语言指令执行管理操作
"""
import json
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from models import (
    User, UserRole, Course, ChatHistory, BlogPost,
    PodcastEpisode, QuizAttempt, LearningProgress, KBDocument
)


class AdminAgentTools:
    """管理员Agent工具集"""

    def __init__(self, db: Session):
        self.db = db

    # ==================== 用户管理工具 ====================

    def user_list(self, role: str = None, status: int = None,
                  days: int = None, limit: int = 20) -> Dict[str, Any]:
        """获取用户列表

        Args:
            role: 用户角色过滤 (student/teacher/admin)
            status: 状态过滤 (1=正常, 0=禁用)
            days: 最近N天注册的用户
            limit: 返回数量限制
        """
        query = self.db.query(User)

        if role:
            role_enum = getattr(UserRole, role, None)
            if role_enum:
                query = query.filter(User.role == role_enum)

        if status is not None:
            query = query.filter(User.status == status)

        if days:
            since = datetime.now() - timedelta(days=days)
            query = query.filter(User.create_time >= since)

        users = query.order_by(desc(User.create_time)).limit(limit).all()

        return {
            "total": query.count(),
            "users": [
                {
                    "id": u.id,
                    "username": u.username,
                    "email": u.email,
                    "role": u.role.value if u.role else "unknown",
                    "status": "正常" if u.status == 1 else "禁用",
                    "create_time": u.create_time.strftime("%Y-%m-%d %H:%M") if u.create_time else None,
                    "last_login": u.last_login_time.strftime("%Y-%m-%d %H:%M") if u.last_login_time else "从未登录"
                }
                for u in users
            ]
        }

    def user_stats(self) -> Dict[str, Any]:
        """获取用户统计数据"""
        total = self.db.query(User).count()

        # 按角色统计
        role_stats = {}
        for role in UserRole:
            count = self.db.query(User).filter(User.role == role).count()
            role_stats[role.value] = count

        # 今日新增
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_new = self.db.query(User).filter(User.create_time >= today).count()

        # 本周新增
        week_ago = datetime.now() - timedelta(days=7)
        week_new = self.db.query(User).filter(User.create_time >= week_ago).count()

        # 活跃用户（7天内登录）
        active_users = self.db.query(User).filter(
            User.last_login_time >= week_ago
        ).count()

        # 禁用用户
        disabled = self.db.query(User).filter(User.status == 0).count()

        return {
            "total": total,
            "by_role": role_stats,
            "today_new": today_new,
            "week_new": week_new,
            "active_7days": active_users,
            "disabled": disabled
        }

    def user_update(self, user_id: int, status: int = None,
                    role: str = None) -> Dict[str, Any]:
        """更新用户信息

        Args:
            user_id: 用户ID
            status: 新状态 (1=启用, 0=禁用)
            role: 新角色
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"success": False, "error": "用户不存在"}

        changes = []
        if status is not None:
            old_status = "正常" if user.status == 1 else "禁用"
            user.status = status
            new_status = "正常" if status == 1 else "禁用"
            changes.append(f"状态: {old_status} -> {new_status}")

        if role:
            role_enum = getattr(UserRole, role, None)
            if role_enum:
                old_role = user.role.value if user.role else "unknown"
                user.role = role_enum
                changes.append(f"角色: {old_role} -> {role}")

        self.db.commit()

        return {
            "success": True,
            "user_id": user_id,
            "username": user.username,
            "changes": changes
        }

    # ==================== 课程管理工具 ====================

    def course_list(self, category: str = None, status: int = None,
                    limit: int = 20) -> Dict[str, Any]:
        """获取课程列表"""
        query = self.db.query(Course)

        if category:
            query = query.filter(Course.category == category)

        if status is not None:
            query = query.filter(Course.status == status)

        courses = query.order_by(desc(Course.create_time)).limit(limit).all()

        return {
            "total": query.count(),
            "courses": [
                {
                    "id": c.id,
                    "title": c.title,
                    "category": c.category,
                    "level": c.level,
                    "teacher_id": c.teacher_id,
                    "student_count": c.student_count,
                    "view_count": c.view_count,
                    "status": "已发布" if c.status == 1 else "草稿",
                    "create_time": c.create_time.strftime("%Y-%m-%d") if c.create_time else None
                }
                for c in courses
            ]
        }

    def course_stats(self) -> Dict[str, Any]:
        """获取课程统计"""
        total = self.db.query(Course).count()
        published = self.db.query(Course).filter(Course.status == 1).count()

        # 按分类统计
        category_stats = self.db.query(
            Course.category, func.count(Course.id)
        ).group_by(Course.category).all()

        # 按难度统计
        level_stats = self.db.query(
            Course.level, func.count(Course.id)
        ).group_by(Course.level).all()

        # 总学习人次
        total_students = self.db.query(func.sum(Course.student_count)).scalar() or 0
        total_views = self.db.query(func.sum(Course.view_count)).scalar() or 0

        return {
            "total": total,
            "published": published,
            "draft": total - published,
            "by_category": {cat: cnt for cat, cnt in category_stats if cat},
            "by_level": {lvl: cnt for lvl, cnt in level_stats if lvl},
            "total_enrollments": total_students,
            "total_views": total_views
        }

    # ==================== 内容统计工具 ====================

    def content_stats(self) -> Dict[str, Any]:
        """获取内容统计（博客、播客等）"""
        # 博客统计
        blog_total = self.db.query(BlogPost).count()
        blog_published = self.db.query(BlogPost).filter(
            BlogPost.status == 'published'
        ).count()

        # 播客统计
        podcast_total = self.db.query(PodcastEpisode).count()
        podcast_ready = self.db.query(PodcastEpisode).filter(
            PodcastEpisode.status == 'ready'
        ).count()

        # 知识库文档
        kb_total = self.db.query(KBDocument).count()

        return {
            "blog": {
                "total": blog_total,
                "published": blog_published,
                "draft": blog_total - blog_published
            },
            "podcast": {
                "total": podcast_total,
                "ready": podcast_ready,
                "draft": podcast_total - podcast_ready
            },
            "knowledge_base": {
                "documents": kb_total
            }
        }

    # ==================== 学习数据统计 ====================

    def learning_stats(self, days: int = 7) -> Dict[str, Any]:
        """获取学习数据统计"""
        since = datetime.now() - timedelta(days=days)

        # 对话统计
        chat_count = self.db.query(ChatHistory).filter(
            ChatHistory.create_time >= since
        ).count()

        # 答题统计
        quiz_total = self.db.query(QuizAttempt).filter(
            QuizAttempt.create_time >= since
        ).count()

        quiz_correct = self.db.query(QuizAttempt).filter(
            and_(
                QuizAttempt.create_time >= since,
                QuizAttempt.is_correct == 1
            )
        ).count()

        # 活跃学习者
        active_learners = self.db.query(
            func.count(func.distinct(ChatHistory.user_id))
        ).filter(ChatHistory.create_time >= since).scalar() or 0

        # 每日对话趋势
        daily_chats = []
        for i in range(days):
            day = datetime.now() - timedelta(days=i)
            day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            count = self.db.query(ChatHistory).filter(
                and_(
                    ChatHistory.create_time >= day_start,
                    ChatHistory.create_time < day_end
                )
            ).count()
            daily_chats.append({
                "date": day_start.strftime("%m-%d"),
                "count": count
            })

        return {
            "period_days": days,
            "chat_count": chat_count,
            "quiz_total": quiz_total,
            "quiz_correct": quiz_correct,
            "quiz_accuracy": round(quiz_correct / quiz_total * 100, 1) if quiz_total > 0 else 0,
            "active_learners": active_learners,
            "daily_trend": list(reversed(daily_chats))
        }

    # ==================== 报告生成 ====================

    def generate_report(self, report_type: str = "weekly") -> Dict[str, Any]:
        """生成运营报告

        Args:
            report_type: 报告类型 (daily/weekly/monthly)
        """
        days_map = {"daily": 1, "weekly": 7, "monthly": 30}
        days = days_map.get(report_type, 7)

        user_stats = self.user_stats()
        course_stats = self.course_stats()
        content_stats = self.content_stats()
        learning_stats = self.learning_stats(days)

        report = {
            "report_type": report_type,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "period": f"最近{days}天",
            "summary": {
                "total_users": user_stats["total"],
                "new_users": user_stats["week_new"] if report_type == "weekly" else user_stats["today_new"],
                "active_users": user_stats["active_7days"],
                "total_courses": course_stats["total"],
                "total_chats": learning_stats["chat_count"],
                "quiz_accuracy": f"{learning_stats['quiz_accuracy']}%"
            },
            "details": {
                "users": user_stats,
                "courses": course_stats,
                "content": content_stats,
                "learning": learning_stats
            }
        }

        return report


class AdminAgent:
    """管理员智能体 - 自然语言指令处理"""

    def __init__(self, db: Session):
        self.db = db
        self.tools = AdminAgentTools(db)
        self.tool_descriptions = self._get_tool_descriptions()

    def _get_tool_descriptions(self) -> str:
        """获取工具描述，用于AI理解"""
        return """
可用工具列表：

1. user_list - 获取用户列表
   参数: role(角色:student/teacher/admin), status(状态:1正常/0禁用), days(最近N天), limit(数量限制)
   示例: "显示所有教师" -> user_list(role="teacher")
   示例: "今天新注册的用户" -> user_list(days=1)

2. user_stats - 获取用户统计数据
   参数: 无
   示例: "用户统计" -> user_stats()

3. user_update - 更新用户状态或角色
   参数: user_id(用户ID), status(新状态), role(新角色)
   示例: "禁用用户ID为5的账号" -> user_update(user_id=5, status=0)

4. course_list - 获取课程列表
   参数: category(分类), status(状态), limit(数量)
   示例: "显示人工智能分类的课程" -> course_list(category="人工智能")

5. course_stats - 获取课程统计
   参数: 无
   示例: "课程统计数据" -> course_stats()

6. content_stats - 获取内容统计（博客、播客等）
   参数: 无
   示例: "内容统计" -> content_stats()

7. learning_stats - 获取学习数据统计
   参数: days(统计天数，默认7)
   示例: "最近30天的学习数据" -> learning_stats(days=30)

8. generate_report - 生成运营报告
   参数: report_type(报告类型: daily/weekly/monthly)
   示例: "生成周报" -> generate_report(report_type="weekly")
"""

    async def process_command(self, command: str) -> Dict[str, Any]:
        """处理自然语言指令

        Args:
            command: 用户的自然语言指令

        Returns:
            执行结果
        """
        # 解析指令
        intent = self._parse_intent(command)

        if not intent:
            return {
                "success": False,
                "error": "无法理解您的指令，请尝试更明确的表述",
                "suggestions": [
                    "显示用户统计",
                    "今天新注册的用户",
                    "生成周报",
                    "课程统计数据"
                ]
            }

        # 执行对应工具
        tool_name = intent["tool"]
        params = intent.get("params", {})

        try:
            result = self._execute_tool(tool_name, params)
            return {
                "success": True,
                "tool": tool_name,
                "params": params,
                "result": result,
                "summary": self._generate_summary(tool_name, result)
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"执行失败: {str(e)}",
                "tool": tool_name,
                "params": params
            }

    def _parse_intent(self, command: str) -> Optional[Dict[str, Any]]:
        """解析用户意图（基于规则的简单解析）"""
        command = command.lower().strip()

        # 用户统计相关
        if any(kw in command for kw in ["用户统计", "用户数据", "用户概况"]):
            return {"tool": "user_stats", "params": {}}

        # 用户列表相关
        if "用户" in command and any(kw in command for kw in ["列表", "显示", "查看", "所有"]):
            params = {"limit": 20}

            # 角色过滤
            if "教师" in command or "老师" in command:
                params["role"] = "teacher"
            elif "学生" in command:
                params["role"] = "student"
            elif "管理员" in command:
                params["role"] = "admin"

            # 状态过滤
            if "禁用" in command:
                params["status"] = 0
            elif "正常" in command or "启用" in command:
                params["status"] = 1

            # 时间过滤
            if "今天" in command or "今日" in command:
                params["days"] = 1
            elif "本周" in command or "这周" in command:
                params["days"] = 7
            elif "本月" in command or "这个月" in command:
                params["days"] = 30

            # 提取数字
            numbers = re.findall(r'\d+', command)
            if numbers:
                if "天" in command:
                    params["days"] = int(numbers[0])
                elif any(kw in command for kw in ["条", "个", "位"]):
                    params["limit"] = int(numbers[0])

            return {"tool": "user_list", "params": params}

        # 课程统计
        if any(kw in command for kw in ["课程统计", "课程数据", "课程概况"]):
            return {"tool": "course_stats", "params": {}}

        # 课程列表
        if "课程" in command and any(kw in command for kw in ["列表", "显示", "查看", "所有"]):
            params = {"limit": 20}
            # 分类过滤
            categories = ["人工智能", "编程语言", "计算机基础", "软件开发"]
            for cat in categories:
                if cat in command:
                    params["category"] = cat
                    break
            return {"tool": "course_list", "params": params}

        # 内容统计
        if any(kw in command for kw in ["内容统计", "博客统计", "播客统计"]):
            return {"tool": "content_stats", "params": {}}

        # 学习统计
        if any(kw in command for kw in ["学习统计", "学习数据", "对话统计", "答题统计"]):
            params = {"days": 7}
            numbers = re.findall(r'\d+', command)
            if numbers and "天" in command:
                params["days"] = int(numbers[0])
            return {"tool": "learning_stats", "params": params}

        # 生成报告
        if "报告" in command or "报表" in command:
            report_type = "weekly"
            if "日" in command or "今天" in command:
                report_type = "daily"
            elif "月" in command:
                report_type = "monthly"
            return {"tool": "generate_report", "params": {"report_type": report_type}}

        # 用户操作
        if "禁用" in command and "用户" in command:
            numbers = re.findall(r'\d+', command)
            if numbers:
                return {"tool": "user_update", "params": {"user_id": int(numbers[0]), "status": 0}}

        if "启用" in command and "用户" in command:
            numbers = re.findall(r'\d+', command)
            if numbers:
                return {"tool": "user_update", "params": {"user_id": int(numbers[0]), "status": 1}}

        return None

    def _execute_tool(self, tool_name: str, params: Dict[str, Any]) -> Any:
        """执行工具"""
        tool_map = {
            "user_list": self.tools.user_list,
            "user_stats": self.tools.user_stats,
            "user_update": self.tools.user_update,
            "course_list": self.tools.course_list,
            "course_stats": self.tools.course_stats,
            "content_stats": self.tools.content_stats,
            "learning_stats": self.tools.learning_stats,
            "generate_report": self.tools.generate_report
        }

        tool = tool_map.get(tool_name)
        if not tool:
            raise ValueError(f"未知工具: {tool_name}")

        return tool(**params)

    def _generate_summary(self, tool_name: str, result: Dict[str, Any]) -> str:
        """生成结果摘要"""
        if tool_name == "user_stats":
            return f"系统共有 {result['total']} 名用户，今日新增 {result['today_new']} 人，7天活跃用户 {result['active_7days']} 人"

        elif tool_name == "user_list":
            return f"找到 {result['total']} 名用户，显示前 {len(result['users'])} 条记录"

        elif tool_name == "course_stats":
            return f"共有 {result['total']} 门课程，已发布 {result['published']} 门，总学习人次 {result['total_enrollments']}"

        elif tool_name == "course_list":
            return f"找到 {result['total']} 门课程"

        elif tool_name == "content_stats":
            return f"博客 {result['blog']['total']} 篇，播客 {result['podcast']['total']} 期，知识库文档 {result['knowledge_base']['documents']} 份"

        elif tool_name == "learning_stats":
            return f"最近{result['period_days']}天：对话 {result['chat_count']} 次，答题 {result['quiz_total']} 次，正确率 {result['quiz_accuracy']}%"

        elif tool_name == "generate_report":
            return f"{result['report_type']}报告已生成，统计周期：{result['period']}"

        elif tool_name == "user_update":
            if result.get("success"):
                return f"用户 {result['username']} 更新成功：{', '.join(result['changes'])}"
            else:
                return f"更新失败：{result.get('error', '未知错误')}"

        return "操作完成"


def get_admin_agent(db: Session) -> AdminAgent:
    """获取管理员Agent实例"""
    return AdminAgent(db)
