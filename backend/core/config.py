"""应用配置管理 —— 通过环境变量 / .env 文件加载配置。"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "MicroAgent"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # 数据库
    DATABASE_URL: str = "sqlite+aiosqlite:///./microagent.db"

    # ChromaDB 向量数据库（嵌入式模式，数据持久化到本地路径）
    CHROMA_PERSIST_DIR: str = "./chroma_data"

    # LLM 配置
    LLM_PROVIDER: str = "openai"
    LLM_API_KEY: str = ""
    LLM_API_BASE: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o"

    # Embedding 模型
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    # CORS 允许的前端来源
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # 知识库文档分块
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
