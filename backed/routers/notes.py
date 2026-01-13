"""
笔记功能后端路由
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import User, StudyNote, Course, Chapter
from utils.auth import get_current_user
from pydantic import BaseModel, Field
from datetime import datetime

router = APIRouter(prefix="/notes", tags=["学习笔记"])

class NoteBase(BaseModel):
    title: str
    content: str
    course_id: Optional[int] = None
    chapter_id: Optional[int] = None
    note_type: str = "text"
    tags: Optional[str] = None
    is_public: bool = False

class NoteCreate(NoteBase):
    pass

class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[str] = None
    is_public: Optional[bool] = None

@router.post("/", summary="创建笔记")
async def create_note(note_data: NoteCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    new_note = StudyNote(user_id=current_user.id, **note_data.dict())
    db.add(new_note)
    db.commit()
    db.refresh(new_note)
    return new_note

@router.get("/", summary="获取笔记列表")
async def get_notes(course_id: int = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(StudyNote).filter(StudyNote.user_id == current_user.id)
    if course_id:
        query = query.filter(StudyNote.course_id == course_id)
    return query.order_by(StudyNote.update_time.desc()).all()

@router.get("/{note_id}", summary="获取笔记详情")
async def get_note(note_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    return note

@router.put("/{note_id}", summary="更新笔记")
async def update_note(note_id: int, note_data: NoteUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    for key, value in note_data.dict(exclude_unset=True).items():
        setattr(note, key, value)
    db.commit()
    db.refresh(note)
    return note

@router.delete("/{note_id}", summary="删除笔记")
async def delete_note(note_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    db.delete(note)
    db.commit()
    return {"message": "删除成功"}
