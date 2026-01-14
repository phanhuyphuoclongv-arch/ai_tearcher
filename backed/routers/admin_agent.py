"""
管理员智能体API路由
支持自然语言指令执行管理操作
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from database import get_db
from models import User, UserRole
from services.admin_agent_service import get_admin_agent, AdminAgentTools
from utils.auth import get_current_user


router = APIRouter(prefix="/admin-agent", tags=["管理员智能体"])


# ==================== 请求/响应模型 ====================

class CommandRequest(BaseModel):
    """自然语言指令请求"""
    command: str


class CommandResponse(BaseModel):
    """指令执行响应"""
    success: bool
    tool: Optional[str] = None
    params: Optional[Dict[str, Any]] = None
    result: Optional[Dict[str, Any]] = None
    summary: Optional[str] = None
    error: Optional[str] = None
    suggestions: Optional[List[str]] = None


class UserListRequest(BaseModel):
    """用户列表请求"""
    role: Optional[str] = None
    status: Optional[int] = None
    days: Optional[int] = None
    limit: int = 20


class UserUpdateRequest(BaseModel):
    """用户更新请求"""
    status: Optional[int] = None
    role: Optional[str] = None


class CourseListRequest(BaseModel):
    """课程列表请求"""
    category: Optional[str] = None
    status: Optional[int] = None
    limit: int = 20


class ReportRequest(BaseModel):
    """报告生成请求"""
    report_type: str = "weekly"  # daily/weekly/monthly


# ==================== 权限检查 ====================

def check_admin_permission(user: User):
    """检查管理员权限"""
    if user.role != UserRole.admin:
        raise HTTPException(
            status_code=403,
            detail="需要管理员权限"
        )


# ==================== 自然语言指令接口 ====================

@router.post("/command", response_model=CommandResponse, summary="执行自然语言指令")
async def execute_command(
    request: CommandRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    执行自然语言管理指令

    示例指令:
    - "显示用户统计"
    - "今天新注册的用户"
    - "生成周报"
    - "显示所有教师"
    - "课程统计数据"
    - "最近7天的学习数据"
    """
    check_admin_permission(current_user)

    if not request.command.strip():
        raise HTTPException(status_code=400, detail="指令不能为空")

    agent = get_admin_agent(db)
    result = await agent.process_command(request.command)

    return CommandResponse(**result)


# ==================== 直接调用工具接口 ====================

@router.get("/users/stats", summary="获取用户统计")
async def get_user_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户统计数据"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.user_stats()


@router.post("/users/list", summary="获取用户列表")
async def get_user_list(
    request: UserListRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户列表（支持过滤）"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.user_list(
        role=request.role,
        status=request.status,
        days=request.days,
        limit=request.limit
    )


@router.put("/users/{user_id}", summary="更新用户")
async def update_user(
    user_id: int,
    request: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新用户状态或角色"""
    check_admin_permission(current_user)

    # 防止管理员禁用自己
    if user_id == current_user.id and request.status == 0:
        raise HTTPException(status_code=400, detail="不能禁用自己的账号")

    tools = AdminAgentTools(db)
    result = tools.user_update(
        user_id=user_id,
        status=request.status,
        role=request.role
    )

    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "更新失败"))

    return result


@router.get("/courses/stats", summary="获取课程统计")
async def get_course_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取课程统计数据"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.course_stats()


@router.post("/courses/list", summary="获取课程列表")
async def get_course_list(
    request: CourseListRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取课程列表（支持过滤）"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.course_list(
        category=request.category,
        status=request.status,
        limit=request.limit
    )


@router.get("/content/stats", summary="获取内容统计")
async def get_content_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取内容统计（博客、播客等）"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.content_stats()


@router.get("/learning/stats", summary="获取学习统计")
async def get_learning_stats(
    days: int = 7,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取学习数据统计"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)
    return tools.learning_stats(days=days)


@router.post("/reports/generate", summary="生成运营报告")
async def generate_report(
    request: ReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """生成运营报告"""
    check_admin_permission(current_user)

    if request.report_type not in ["daily", "weekly", "monthly"]:
        raise HTTPException(status_code=400, detail="无效的报告类型")

    tools = AdminAgentTools(db)
    return tools.generate_report(report_type=request.report_type)


# ==================== 仪表板数据接口 ====================

@router.get("/dashboard", summary="获取仪表板数据")
async def get_dashboard_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取管理员仪表板所需的所有数据"""
    check_admin_permission(current_user)

    tools = AdminAgentTools(db)

    return {
        "user_stats": tools.user_stats(),
        "course_stats": tools.course_stats(),
        "content_stats": tools.content_stats(),
        "learning_stats": tools.learning_stats(days=7)
    }
