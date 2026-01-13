"""
User Profile Service
用户画像服务：管理用户学习画像，个性化回答
"""
import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from sqlalchemy.orm import Session

from models import User


class UserLevel(str, Enum):
    """用户水平"""
    BEGINNER = "beginner"           # 初学者
    INTERMEDIATE = "intermediate"   # 有一定基础
    ADVANCED = "advanced"           # 高级/专业


class LearningPurpose(str, Enum):
    """学习目的"""
    LEARNING = "learning"       # 日常学习
    EXAM = "exam"               # 考试备考
    INTERVIEW = "interview"     # 面试准备
    DEFENSE = "defense"         # 答辩准备
    RESEARCH = "research"       # 科研/论文


class PreferredStyle(str, Enum):
    """偏好风格"""
    CONCISE = "concise"             # 简洁直接
    DETAILED = "detailed"           # 详细全面
    EXAMPLE_HEAVY = "example_heavy" # 多举例子
    FORMULA_FRIENDLY = "formula_friendly"  # 喜欢公式推导


@dataclass
class UserProfile:
    """用户画像"""
    user_id: int
    level: UserLevel = UserLevel.INTERMEDIATE
    purpose: LearningPurpose = LearningPurpose.LEARNING
    style: PreferredStyle = PreferredStyle.DETAILED
    weak_points: List[str] = field(default_factory=list)
    mastered_points: List[str] = field(default_factory=list)
    interaction_count: int = 0
    correct_rate: float = 0.0
    preferred_depth: str = "standard"
    last_topics: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "user_id": self.user_id,
            "level": self.level.value if isinstance(self.level, Enum) else self.level,
            "purpose": self.purpose.value if isinstance(self.purpose, Enum) else self.purpose,
            "style": self.style.value if isinstance(self.style, Enum) else self.style,
            "weak_points": self.weak_points,
            "mastered_points": self.mastered_points,
            "interaction_count": self.interaction_count,
            "correct_rate": self.correct_rate,
            "preferred_depth": self.preferred_depth,
            "last_topics": self.last_topics[-10:],  # 只保留最近10个
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserProfile":
        """从字典创建"""
        return cls(
            user_id=data.get("user_id", 0),
            level=UserLevel(data.get("level", "intermediate")),
            purpose=LearningPurpose(data.get("purpose", "learning")),
            style=PreferredStyle(data.get("style", "detailed")),
            weak_points=data.get("weak_points", []),
            mastered_points=data.get("mastered_points", []),
            interaction_count=data.get("interaction_count", 0),
            correct_rate=data.get("correct_rate", 0.0),
            preferred_depth=data.get("preferred_depth", "standard"),
            last_topics=data.get("last_topics", []),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else datetime.now()
        )


class UserProfileService:
    """
    用户画像服务

    功能：
    1. 管理用户学习画像
    2. 根据交互更新画像
    3. 提供个性化建议
    """

    # 内存缓存
    _profiles: Dict[int, UserProfile] = {}

    def __init__(self, db: Session = None):
        self.db = db

    def get_profile(self, user_id: int) -> UserProfile:
        """获取用户画像"""
        # 先从缓存获取
        if user_id in self._profiles:
            return self._profiles[user_id]

        # 从数据库获取（如果有）
        if self.db:
            user = self.db.query(User).filter(User.id == user_id).first()
            if user and hasattr(user, 'profile_data') and user.profile_data:
                try:
                    profile = UserProfile.from_dict(json.loads(user.profile_data))
                    self._profiles[user_id] = profile
                    return profile
                except (json.JSONDecodeError, KeyError):
                    pass

        # 创建默认画像
        profile = UserProfile(user_id=user_id)
        self._profiles[user_id] = profile
        return profile

    def update_profile(self, user_id: int, updates: Dict[str, Any]) -> UserProfile:
        """更新用户画像"""
        profile = self.get_profile(user_id)

        # 更新字段
        if "level" in updates:
            profile.level = UserLevel(updates["level"])
        if "purpose" in updates:
            profile.purpose = LearningPurpose(updates["purpose"])
        if "style" in updates:
            profile.style = PreferredStyle(updates["style"])
        if "preferred_depth" in updates:
            profile.preferred_depth = updates["preferred_depth"]
        if "weak_points" in updates:
            profile.weak_points = updates["weak_points"]
        if "mastered_points" in updates:
            profile.mastered_points = updates["mastered_points"]

        profile.updated_at = datetime.now()
        self._profiles[user_id] = profile

        # 持久化到数据库
        self._save_to_db(user_id, profile)

        return profile

    def record_interaction(
        self,
        user_id: int,
        topic: str,
        is_correct: Optional[bool] = None,
        difficulty: str = "medium"
    ):
        """记录用户交互"""
        profile = self.get_profile(user_id)

        # 更新交互计数
        profile.interaction_count += 1

        # 更新最近话题
        if topic and topic not in profile.last_topics:
            profile.last_topics.append(topic)
            if len(profile.last_topics) > 10:
                profile.last_topics = profile.last_topics[-10:]

        # 更新正确率（如果是答题）
        if is_correct is not None:
            total = profile.interaction_count
            current_correct = profile.correct_rate * (total - 1)
            if is_correct:
                current_correct += 1
            profile.correct_rate = current_correct / total

            # 根据答题情况更新薄弱点
            if not is_correct and topic:
                if topic not in profile.weak_points:
                    profile.weak_points.append(topic)
            elif is_correct and topic:
                if topic in profile.weak_points:
                    profile.weak_points.remove(topic)
                if topic not in profile.mastered_points:
                    profile.mastered_points.append(topic)

        profile.updated_at = datetime.now()
        self._profiles[user_id] = profile
        self._save_to_db(user_id, profile)

    def infer_level_from_interactions(self, user_id: int) -> UserLevel:
        """根据交互推断用户水平"""
        profile = self.get_profile(user_id)

        if profile.interaction_count < 5:
            return profile.level  # 交互太少，保持原有水平

        # 根据正确率和掌握知识点数量推断
        if profile.correct_rate >= 0.8 and len(profile.mastered_points) >= 10:
            return UserLevel.ADVANCED
        elif profile.correct_rate >= 0.6 or len(profile.mastered_points) >= 5:
            return UserLevel.INTERMEDIATE
        else:
            return UserLevel.BEGINNER

    def get_personalization_hints(self, user_id: int) -> Dict[str, Any]:
        """获取个性化提示，用于生成回答"""
        profile = self.get_profile(user_id)

        hints = {
            "level": profile.level.value,
            "purpose": profile.purpose.value,
            "style": profile.style.value,
            "preferred_depth": profile.preferred_depth,
            "weak_points": profile.weak_points[:5],  # 最多5个薄弱点
            "recent_topics": profile.last_topics[-5:],  # 最近5个话题
        }

        # 生成语言风格建议
        style_hints = []
        if profile.level == UserLevel.BEGINNER:
            style_hints.append("使用通俗易懂的语言")
            style_hints.append("多用类比和生活化例子")
            style_hints.append("避免过多专业术语")
        elif profile.level == UserLevel.ADVANCED:
            style_hints.append("可以使用专业术语")
            style_hints.append("可以包含公式推导")
            style_hints.append("可以讨论前沿进展")

        if profile.purpose == LearningPurpose.DEFENSE:
            style_hints.append("强调动机-方法-实验-结论结构")
            style_hints.append("准备可能的追问")
            style_hints.append("给出不同时长版本的回答")
        elif profile.purpose == LearningPurpose.INTERVIEW:
            style_hints.append("突出关键得分点")
            style_hints.append("准备追问应对")
            style_hints.append("注意表达的专业性")
        elif profile.purpose == LearningPurpose.EXAM:
            style_hints.append("强调考点和得分点")
            style_hints.append("突出易错点")
            style_hints.append("提供记忆技巧")

        if profile.style == PreferredStyle.EXAMPLE_HEAVY:
            style_hints.append("多举具体例子")
        elif profile.style == PreferredStyle.FORMULA_FRIENDLY:
            style_hints.append("包含数学公式推导")
        elif profile.style == PreferredStyle.CONCISE:
            style_hints.append("回答简洁直接")

        hints["style_hints"] = style_hints

        # 如果有薄弱点，提示重点关注
        if profile.weak_points:
            hints["attention_note"] = f"用户在以下知识点较薄弱，如涉及请详细解释：{', '.join(profile.weak_points[:3])}"

        return hints

    def _save_to_db(self, user_id: int, profile: UserProfile):
        """保存到数据库"""
        if not self.db:
            return

        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if user and hasattr(user, 'profile_data'):
                user.profile_data = json.dumps(profile.to_dict(), ensure_ascii=False)
                self.db.commit()
        except Exception as e:
            print(f"保存用户画像失败: {e}")
            self.db.rollback()


# 全局服务获取函数
def get_user_profile_service(db: Session = None) -> UserProfileService:
    """获取用户画像服务实例"""
    return UserProfileService(db)
