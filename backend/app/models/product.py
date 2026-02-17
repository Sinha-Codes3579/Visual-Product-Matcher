from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import datetime
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)
    
    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class ProductBase(BaseModel):
    name: str
    category: str
    brand: Optional[str] = None
    color: Optional[str] = None
    gender: Optional[str] = None
    price: float
    imageUrl: str
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}

class ProductCreate(ProductBase):
    pass

class Product(ProductBase):
    id: str = Field(default_factory=lambda: str(ObjectId()), alias="_id")
    embedding: Optional[List[float]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class ProductMatch(Product):
    similarity: float

class SearchQuery(BaseModel):
    image: Optional[str] = None  # base64 image
    imageUrl: Optional[str] = None
    filters: Optional[Dict[str, Any]] = {}
    top_k: int = 10

class FilterOptions(BaseModel):
    categories: List[str] = []
    brands: List[str] = []
    colors: List[str] = []
    genders: List[str] = []