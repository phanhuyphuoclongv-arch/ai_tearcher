from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime
from database import get_db
from models import User
from schemas.user import UserResponse, UserUpdate
from utils.auth import get_current_user, require_roles, get_password_hash
from typing import Optional
from pydantic import BaseModel, EmailStr
import csv
import io

router = APIRouter(prefix="/user-management", tags=["用户管理"])


class UserCreateRequest(BaseModel):
    email: EmailStr
    username: str
    password: str
    role: str
    phone: Optional[str] = None


class UserUpdateRequest(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    status: Optional[int] = None


@router.get("/users", response_model=list[UserResponse], summary="获取用户列表")
async def get_users(
    role: Optional[str] = None,
    status: Optional[int] = None,
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """
    获取用户列表（仅管理员）
    - role: 角色筛选 (student/teacher/admin)
    - status: 状态筛选 (1:启用 0:禁用)
    - keyword: 关键词搜索（用户名、邮箱）
    """
    query = db.query(User)
    
    # 角色筛选
    if role:
        query = query.filter(User.role == role)
    
    # 状态筛选
    if status is not None:
        query = query.filter(User.status == status)
    
    # 关键词搜索
    if keyword:
        query = query.filter(
            (User.username.like(f"%{keyword}%")) |
            (User.email.like(f"%{keyword}%"))
        )
    
    # 分页
    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return users


@router.get("/users/{user_id}", response_model=UserResponse, summary="获取用户详情")
async def get_user_detail(
    user_id: int,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """获取用户详情（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return user


@router.post("/users", response_model=UserResponse, summary="创建用户")
async def create_user(
    user_data: UserCreateRequest,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """创建用户（仅管理员）"""
    # 检查邮箱是否已存在
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册"
        )
    
    # 创建用户
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        password_hash=get_password_hash(user_data.password),
        role=user_data.role,
        phone=user_data.phone,
        status=1,
        create_time=datetime.now()
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user


@router.put("/users/{user_id}", response_model=UserResponse, summary="更新用户信息")
async def update_user(
    user_id: int,
    user_data: UserUpdateRequest,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """更新用户信息（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新字段
    update_data = user_data.dict(exclude_unset=True)
    
    # 检查邮箱是否被其他用户使用
    if 'email' in update_data:
        existing = db.query(User).filter(
            User.email == update_data['email'],
            User.id != user_id
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该邮箱已被其他用户使用"
            )
    
    for field, value in update_data.items():
        setattr(user, field, value)
    
    user.update_time = datetime.now()
    db.commit()
    db.refresh(user)
    
    return user


@router.delete("/users/{user_id}", summary="删除用户")
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """删除用户（仅管理员）"""
    # 不允许删除自己
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能删除自己的账号"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    db.delete(user)
    db.commit()
    
    return {"message": "删除成功"}


@router.post("/users/{user_id}/reset-password", summary="重置用户密码")
async def reset_user_password(
    user_id: int,
    new_password: str,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """重置用户密码（仅管理员）"""
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user.password_hash = get_password_hash(new_password)
    user.update_time = datetime.now()
    db.commit()
    
    return {"message": "密码重置成功"}


@router.post("/users/{user_id}/toggle-status", summary="启用/禁用用户")
async def toggle_user_status(
    user_id: int,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """启用/禁用用户（仅管理员）"""
    # 不允许禁用自己
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="不能禁用自己的账号"
        )
    
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    user.status = 0 if user.status == 1 else 1
    user.update_time = datetime.now()
    db.commit()
    
    return {"message": f"已{'启用' if user.status == 1 else '禁用'}该用户", "status": user.status}


@router.get("/users/export/csv", summary="导出用户数据")
async def export_users(
    role: Optional[str] = None,
    status: Optional[int] = None,
    keyword: Optional[str] = None,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    """导出用户数据为CSV文件（仅管理员）"""
    query = db.query(User)
    
    # 角色筛选
    if role:
        query = query.filter(User.role == role)
    
    # 状态筛选
    if status is not None:
        query = query.filter(User.status == status)
    
    # 关键词搜索
    if keyword:
        query = query.filter(
            (User.username.like(f"%{keyword}%")) |
            (User.email.like(f"%{keyword}%")) |
            (User.real_name.like(f"%{keyword}%"))
        )
    
    users = query.all()
    
    # 创建CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    writer.writerow([
        'ID', '用户名', '邮箱', '手机号', 
        '角色', '状态', '创建时间', '最后登录时间'
    ])
    
    # 写入数据
    role_map = {'student': '学生', 'teacher': '教师', 'admin': '管理员'}
    status_map = {1: '启用', 0: '禁用'}
    
    for user in users:
        writer.writerow([
            user.id,
            user.username,
            user.email,
            user.phone or '',
            role_map.get(user.role, user.role),
            status_map.get(user.status, user.status),
            user.create_time.strftime('%Y-%m-%d %H:%M:%S') if user.create_time else '',
            user.last_login_time.strftime('%Y-%m-%d %H:%M:%S') if user.last_login_time else ''
        ])
    
    # 准备响应
    output.seek(0)
    
    # 添加BOM以支持中文
    content = '\ufeff' + output.getvalue()
    
    return StreamingResponse(
        iter([content.encode('utf-8')]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=users_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        }
    )
