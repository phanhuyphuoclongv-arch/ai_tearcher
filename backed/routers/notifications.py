"""
实时通知功能后端路由
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, Notification
from utils.auth import get_current_user
from pydantic import BaseModel
from typing import List

router = APIRouter(prefix="/notifications", tags=["实时通知"])

@router.get("/", summary="获取通知列表")
async def get_notifications(unread_only: bool = False, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read == 0)
    return query.order_by(Notification.create_time.desc()).limit(50).all()

@router.put("/{notify_id}/read", summary="标记通知为已读")
async def mark_as_read(notify_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notify = db.query(Notification).filter(Notification.id == notify_id, Notification.user_id == current_user.id).first()
    if not notify:
        raise HTTPException(status_code=404, detail="通知不存在")
    notify.is_read = 1
    db.commit()
    return {"message": "已标记为已读"}

@router.put("/read-all", summary="全部标记为已读")
async def mark_all_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == 0).update({"is_read": 1})
    db.commit()
    return {"message": "全部已标记为已读"}

@router.get("/unread-count", summary="获取未读数量")
async def get_unread_count(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == 0).count()
    return {"count": count}
