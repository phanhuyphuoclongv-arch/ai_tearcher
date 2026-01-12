from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
import os
import uuid
import aiofiles
from database import get_db
from models import User, KBDocument
from schemas.chat import KBDocumentCreate, KBDocumentResponse
from utils.auth import get_current_user, require_roles
# 简化版：暂时注释掉RAG相关功能
# from services.vector_store import document_processor, vector_store_service
from config import settings

router = APIRouter(prefix="/knowledge", tags=["知识库"])


@router.post("/upload", response_model=KBDocumentResponse, summary="上传知识库文档")
async def upload_document(
    file: UploadFile = File(...),
    title: str = None,
    category: str = None,
    course_id: int = None,
    description: str = None,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """
    上传知识库文档(仅教师和管理员)
    支持PDF、DOCX、Markdown、TXT格式
    """
    # 检查文件类型
    file_ext = os.path.splitext(file.filename)[1].lower()
    allowed_extensions = {'.pdf', '.docx', '.md', '.txt'}
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    
    # 检查文件大小
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="文件大小超过限制")
    
    # 保存文件
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    
    file_id = str(uuid.uuid4())
    file_name = f"{file_id}{file_ext}"
    file_path = os.path.join(upload_dir, file_name)
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # 处理文档并创建向量索引（简化版：暂不支持）
    try:
        # 简化版：暂时不处理向量化，只保存文件
        vector_index = "pending"  # 待实现
        chunk_count = 1  # 简化处理
        
        # 保存到数据库
        kb_doc = KBDocument(
            title=title or file.filename,
            file_name=file_name,
            file_url=file_path,
            file_type=file_ext[1:],
            file_size=file_size,
            category=category,
            vector_index=vector_index,
            chunk_count=chunk_count,
            upload_user_id=current_user.id,
            course_id=course_id,
            description=description,
            status=1
        )
        
        db.add(kb_doc)
        db.commit()
        db.refresh(kb_doc)
        
        return kb_doc
    except Exception as e:
        # 如果处理失败,删除文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")


@router.get("/documents", response_model=list[KBDocumentResponse], summary="获取知识库文档列表")
async def get_documents(
    category: str = None,
    course_id: int = None,
    status: int = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库文档列表"""
    query = db.query(KBDocument)
    
    if category:
        query = query.filter(KBDocument.category == category)
    if course_id:
        query = query.filter(KBDocument.course_id == course_id)
    if status is not None:
        query = query.filter(KBDocument.status == status)
    
    documents = query.order_by(KBDocument.create_time.desc()).limit(limit).all()
    
    return documents


@router.get("/documents/{doc_id}", response_model=KBDocumentResponse, summary="获取文档详情")
async def get_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库文档详情"""
    doc = db.query(KBDocument).filter(KBDocument.id == doc_id).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return doc


@router.delete("/documents/{doc_id}", summary="删除知识库文档")
async def delete_document(
    doc_id: int,
    current_user: User = Depends(require_roles(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    """删除知识库文档(仅教师和管理员)"""
    doc = db.query(KBDocument).filter(KBDocument.id == doc_id).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    # 删除文件
    if os.path.exists(doc.file_url):
        os.remove(doc.file_url)
    
    # 从数据库删除
    db.delete(doc)
    db.commit()
    
    return {"message": "删除成功"}
