
from dotenv import load_dotenv

load_dotenv()
import os
from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    # MongoDB
    MONGODB_URI: str = os.getenv("MONGODB_URI")
    MONGODB_DB: str = "visual_matcher"
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Models
    PRIMARY_MODEL: str = os.getenv("PRIMARY_MODEL", "clip")  # clip or mobilenet
    EMBEDDING_DIM: int = 512  # CLIP is 512, MobileNet is 1280 but we'll normalize
    
    # Paths
    FAISS_INDEX_PATH: str = "data/faiss.index"
    PRODUCTS_JSON_PATH: str = "data/products.json"
    
    # API
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Visual Product Matcher"
    
    # CORS
    BACKEND_CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]

settings = Settings()