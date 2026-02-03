"""
笔记功能后端路由
包含：基础CRUD + AI增强功能（摘要、优化、标签、思维导图）
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from database import get_db
from models import User, StudyNote, Course, Chapter, ConceptNode, ConceptEdge
from utils.auth import get_current_user
from pydantic import BaseModel, Field
from datetime import datetime
from services.note_ai_service import get_note_ai_service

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


# ==================== AI增强功能 ====================

class SummarizeRequest(BaseModel):
    summary_level: str = "standard"  # brief/standard/detailed
    format: str = "bullet"  # bullet/paragraph/structured

class OptimizeRequest(BaseModel):
    optimize_type: str = "clarity"  # clarity/completeness/style/structure
    target_style: str = "academic"  # academic/concise/casual
    keep_original: bool = True

class GenerateTagsRequest(BaseModel):
    tag_count: int = 5
    tag_type: str = "auto"  # auto/knowledge/concept/difficulty

class MindmapRequest(BaseModel):
    map_type: str = "hierarchy"  # hierarchy/freestyle/logic
    max_depth: int = 3


@router.post("/{note_id}/summarize", summary="AI生成摘要")
async def summarize_note(
    note_id: int,
    request: SummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """生成笔记AI摘要"""
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")

    ai_service = get_note_ai_service(db)

    try:
        # 生成摘要
        result = await ai_service.generate_summary(
            content=note.content,
            summary_level=request.summary_level,
            format_type=request.format
        )

        # 使用事务保存摘要到数据库
        try:
            note.summary = result.get("summary", "")
            db.commit()
        except Exception as db_error:
            db.rollback()
            # 摘要生成成功但保存失败，仍返回结果但添加警告
            result["warning"] = "摘要生成成功，但保存到数据库失败"
            result["db_error"] = str(db_error)

        return result
    except Exception as e:
        # 确保数据库回滚
        db.rollback()
        raise HTTPException(status_code=500, detail=f"生成摘要失败: {str(e)}")


@router.post("/{note_id}/optimize", summary="AI优化润色笔记")
async def optimize_note(
    note_id: int,
    request: OptimizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """优化润色笔记内容"""
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")

    ai_service = get_note_ai_service(db)
    result = await ai_service.optimize_note(
        content=note.content,
        optimize_type=request.optimize_type,
        target_style=request.target_style,
        keep_original=request.keep_original
    )

    # 保存优化后内容到数据库
    note.optimized_content = result.get("optimized", "")
    db.commit()

    return result


@router.post("/{note_id}/generate-tags", summary="AI生成标签")
async def generate_note_tags(
    note_id: int,
    request: GenerateTagsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """为笔记生成AI标签"""
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")

    ai_service = get_note_ai_service(db)
    result = await ai_service.generate_tags(
        content=note.content,
        title=note.title,
        tag_count=request.tag_count,
        tag_type=request.tag_type
    )

    # 保存AI标签到数据库
    note.ai_tags = result.get("tags", [])
    db.commit()

    return result


@router.post("/{note_id}/mindmap", summary="AI生成思维导图")
async def generate_mindmap(
    note_id: int,
    request: MindmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """根据笔记生成思维导图"""
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")

    ai_service = get_note_ai_service(db)
    result = await ai_service.generate_mindmap(
        content=note.content,
        title=note.title,
        map_type=request.map_type,
        max_depth=request.max_depth
    )

    # 可选：保存到concept_maps表
    # 这里简化处理，直接返回结果
    mindmap_id = None

    return {
        "mindmap_id": mindmap_id,
        "map_data": result.get("map_data", {}),
        "summary": result.get("summary", "")
    }


@router.post("/{note_id}/apply-optimized", summary="应用优化后的内容")
async def apply_optimized_content(
    note_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """将优化后的内容应用为笔记正文"""
    note = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.user_id == current_user.id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")

    if not note.optimized_content:
        raise HTTPException(status_code=400, detail="没有优化后的内容可应用")

    note.content = note.optimized_content
    note.optimized_content = None
    db.commit()

    return {"message": "已应用优化内容", "content": note.content}

