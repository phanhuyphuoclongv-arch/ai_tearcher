from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from database import get_db
from models import User, VerificationCode
from schemas.user import UserCreate, UserLogin, UserResponse, Token, UserUpdate, SendCodeRequest
from utils.auth import (
    verify_password, 
    get_password_hash, 
    create_access_token,
    get_current_user
)
from utils.email import send_verification_code, generate_code

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/send-code", summary="发送验证码")
async def send_code(
    request: SendCodeRequest,
    db: Session = Depends(get_db)
):
    """
    发送验证码
    - email: 邮箱地址
    - type: 验证码类型(register/login/reset_password)
    """
    # 检查邮箱是否已注册（仅注册时检查）
    if request.type == "register":
        existing_user = db.query(User).filter(User.email == request.email).first()
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该邮箱已被注册"
            )
    
    # 生成验证码
    code = generate_code()
    
    # 保存到数据库
    verification = VerificationCode(
        email=request.email,
        code=code,
        type=request.type,
        used=0,
        expire_time=datetime.now() + timedelta(minutes=10)
    )
    db.add(verification)
    db.commit()
    
    # 发送邮件
    code_type_map = {
        "register": "注册",
        "login": "登录",
        "reset_password": "重置密码"
    }
    
    success = send_verification_code(
        to_email=request.email,
        code=code,
        code_type=code_type_map.get(request.type, "验证")
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="验证码发送失败，请检查邮箱配置"
        )
    
    return {"message": "验证码已发送，请查收邮件"}


@router.post("/verify-code", summary="验证验证码")
async def verify_code(
    email: str,
    code: str,
    code_type: str,
    db: Session = Depends(get_db)
):
    """
    验证验证码是否正确
    """
    verification = db.query(VerificationCode).filter(
        VerificationCode.email == email,
        VerificationCode.code == code,
        VerificationCode.type == code_type,
        VerificationCode.used == 0,
        VerificationCode.expire_time > datetime.now()
    ).first()
    
    if not verification:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误或已过期"
        )
    
    # 标记为已使用
    verification.used = 1
    db.commit()
    
    return {"message": "验证码正确"}


@router.post("/register", response_model=UserResponse, summary="用户注册")
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    用户注册接口
    - email: 邮箱地址
    - username: 用户名
    - password: 密码(最少6位)
    - role: 角色(student/teacher/admin)
    """
    # 检查邮箱是否已存在
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该邮箱已被注册"
        )
    
    # 创建新用户
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        password=get_password_hash(user_data.password),
        role=user_data.role,
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    return new_user


@router.post("/login", response_model=Token, summary="用户登录")
async def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    用户登录接口
    - email: 邮箱地址
    - password: 密码
    """
    # 查询用户
    user = db.query(User).filter(User.email == login_data.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误"
        )
    
    # 验证密码
    if not verify_password(login_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误"
        )
    
    # 检查账号状态
    if user.status == 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已被禁用"
        )
    
    # 更新最后登录时间
    user.last_login_time = datetime.now()
    db.commit()
    
    # 生成JWT令牌
    access_token = create_access_token(
        data={
            "sub": str(user.id),  # 必须转换为字符串
            "email": user.email,
            "role": user.role
        }
    )
    
    return Token(
        access_token=access_token,
        user=UserResponse.from_orm(user)
    )


@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前登录用户的信息"""
    return current_user


@router.put("/me", response_model=UserResponse, summary="更新当前用户信息")
async def update_me(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新当前用户信息"""
    if user_data.username is not None:
        current_user.username = user_data.username
    if user_data.avatar is not None:
        current_user.avatar = user_data.avatar
    if user_data.phone is not None:
        current_user.phone = user_data.phone
    
    db.commit()
    db.refresh(current_user)
    
    return current_user
