# -*- coding: utf-8 -*-
"""
漫画生成功能Schema
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from models.comic import ComicStyle


# ==================== 请求Schema ====================

class ComicGenerateRequest(BaseModel):
    """漫画生成请求"""
    knowledge_point: str = Field(..., description="知识点", min_length=1, max_length=500)
    style: ComicStyle = Field(default=ComicStyle.cute, description="漫画风格")
    panel_count: int = Field(default=4, ge=1, le=8, description="漫画格数")
    target_audience: str = Field(default="小学生", description="目标受众")


# ==================== 响应Schema ====================

class ComicPanelScript(BaseModel):
    """单格漫画脚本"""
    panel_number: int
    scene_description: str
    character_dialogue: Optional[str] = None
    narration: Optional[str] = None
    visual_prompt: str


class ComicGenerateResponse(BaseModel):
    """漫画生成响应"""
    comic_id: int
    title: str
    status: str
    script: Optional[List[ComicPanelScript]] = None
    image_urls: Optional[List[str]] = None
    final_image_url: Optional[str] = None


class ComicStyleInfo(BaseModel):
    """漫画风格信息"""
    style: str
    name: str
    description: str
    characters: Optional[str] = None  # 经典人物描述
    example_image: Optional[str] = None


class ComicStyleListResponse(BaseModel):
    """漫画风格列表响应"""
    styles: List[ComicStyleInfo]


class ComicHistoryResponse(BaseModel):
    """漫画生成历史"""
    id: int
    knowledge_point: str
    style: str
    panel_count: int
    title: Optional[str] = None
    status: str
    final_image_url: Optional[str] = None
    create_time: datetime


# ==================== 详情Schema ====================

class ComicDetailResponse(BaseModel):
    """漫画详情"""
    id: int
    user_id: int
    knowledge_point: str
    style: str
    panel_count: int
    target_audience: str
    title: Optional[str] = None
    script_json: Optional[dict] = None
    image_urls: Optional[List[str]] = None
    final_image_url: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    create_time: datetime
