from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # 数据库配置
    DATABASE_URL: str = "mysql+pymysql://root:123456@localhost:3306/ai_teacher"
    DATABASE_ECHO: bool = False

    # JWT配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Redis配置
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # 邮件配置
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@aiteacher.com"

    # 文件上传配置
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 104857600  # 100MB

    # AI模型配置
    MODEL_NAME: str = "Qwen/Qwen-7B-Chat"
    MODEL_PATH: str = "models"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    DASHSCOPE_API_KEY: str = ""  # 通义千问/通义万相API密钥
    ZHIPU_API_KEY: str = ""  # 智谱AI图像生成API密钥
    DOUBAO_API_KEY: str = ""  # 豆包 Seedream 4.0 API密钥
    DOUBAO_ENDPOINT_ID: str = ""  # 豆包 Seedream 4.0 推理接入点ID

    # 向量数据库配置
    VECTOR_DB_TYPE: str = "chroma"
    VECTOR_DB_PATH: str = "./vector_db"
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # 应用配置
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:5174,http://localhost:5175,http://localhost:5176,http://localhost:3000"

    # Feature Flags (Agentic RAG)
    ENABLE_ENHANCED_RAG: bool = True
    ENABLE_AGENT_WORKFLOW: bool = True
    ENABLE_BM25_SEARCH: bool = True
    ENABLE_RERANK: bool = True

    # Feature Flags (Blog Generation)
    BLOG_ENABLED: bool = True

    # Feature Flags (Podcast Generation)
    PODCAST_ENABLED: bool = True

    # Feature Flags (Creative Features)
    ROLEPLAY_ENABLED: bool = True
    CONCEPT_MAP_ENABLED: bool = True
    DISCOVER_ENABLED: bool = True

    # Feature Flags (Multimodal - 多模态/看图说话)
    MULTIMODAL_ENABLED: bool = True
    VISION_MODEL_NAME: str = "gpt-4o"  # 支持视觉的模型

    # Feature Flags (Multi-Agent)
    MULTI_AGENT_ENABLED: bool = True

    # Feature Flags (Knowledge Graph)
    KNOWLEDGE_GRAPH_ENABLED: bool = True

    # Seed Data (for demo/testing)
    SEED_ENABLED: bool = True

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
