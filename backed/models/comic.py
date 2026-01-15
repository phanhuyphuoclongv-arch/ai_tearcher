# -*- coding: utf-8 -*-
"""
漫画生成功能数据模型
"""
from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Enum
from sqlalchemy.sql import func
from database import Base
import enum


class ComicStyle(str, enum.Enum):
    """漫画风格"""
    cute = "cute"                   # Q版可爱风格
    american = "american"           # 美漫风格
    watercolor = "watercolor"       # 水彩教育风格
    pixel = "pixel"                 # 像素风格
    ink = "ink"                     # 中国水墨风格
    flat = "flat"                   # 简约扁平风格
    sketch = "sketch"               # 手绘素描风格
    cyberpunk = "cyberpunk"         # 赛博朋克风格
    retro = "retro"                 # 复古卡通风格
    scifi = "scifi"                 # 未来科技风格
    doraemon = "doraemon"           # 哆啦A梦风格
    onepiece = "onepiece"           # 海贼王风格
    ghibli = "ghibli"               # 吉卜力风格
    naruto = "naruto"               # 火影忍者风格
    dragonball = "dragonball"       # 龙珠风格
    shinkai = "shinkai"             # 新海诚风格
    detective = "detective"         # 柯南/侦探风格
    crayon = "crayon"               # 蜡笔小新风格


class ComicGeneration(Base):
    """漫画生成记录"""
    __tablename__ = "comic_generation"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    knowledge_point = Column(String(500), nullable=False, comment="知识点")

    # 生成参数
    style = Column(Enum(ComicStyle), nullable=False, comment="漫画风格")
    panel_count = Column(Integer, default=4, comment="格数")
    target_audience = Column(String(50), default="小学生", comment="目标受众")

    # 生成结果
    title = Column(String(500), comment="漫画标题")
    script_json = Column(JSON, comment="分镜脚本JSON")
    image_urls = Column(JSON, comment="漫画图片URL列表")
    final_image_url = Column(String(500), comment="合成后的完整漫画URL")

    # 状态
    status = Column(Enum('pending', 'generating', 'completed', 'failed'),
                   default='pending', comment="生成状态")
    error_message = Column(Text, comment="错误信息")

    # 时间
    create_time = Column(DateTime, nullable=False, server_default=func.now())
    update_time = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())


class ComicTemplate(Base):
    """漫画模板"""
    __tablename__ = "comic_template"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, comment="模板名称")
    style = Column(Enum(ComicStyle), nullable=False, unique=True)
    description = Column(Text, comment="风格描述")

    # Prompt模板
    system_prompt = Column(Text, comment="系统提示词")
    style_prompt = Column(Text, comment="风格描述Prompt")
    negative_prompt = Column(Text, comment="负面Prompt")

    # 示例
    example_image = Column(String(500), comment="示例图片")

    create_time = Column(DateTime, nullable=False, server_default=func.now())
