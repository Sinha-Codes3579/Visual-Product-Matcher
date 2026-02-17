from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING
from typing import List, Dict, Any, Optional
import logging
from bson import ObjectId
import json

logger = logging.getLogger(__name__)

class MongoService:
    
    def __init__(self, uri: str, db_name: str = "visual_matcher"):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]
        self.products = self.db["products"]
    
    async def initialize(self):
        """Create indexes"""
        await self.products.create_index([("name", ASCENDING)])
        await self.products.create_index([("category", ASCENDING)])
        await self.products.create_index([("brand", ASCENDING)])
        await self.products.create_index([("color", ASCENDING)])
        await self.products.create_index([("gender", ASCENDING)])
        await self.products.create_index([("price", ASCENDING)])
        await self.products.create_index([("name", ASCENDING), ("imageUrl", ASCENDING)], unique=True)
    
    async def get_all_products(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all products with pagination"""
        cursor = self.products.find().skip(skip).limit(limit)
        products = await cursor.to_list(length=limit)
        return products
    
    async def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        try:
            obj_id = ObjectId(product_id)
            return await self.products.find_one({"_id": obj_id})
        except:
            return await self.products.find_one({"id": product_id})
    
    async def get_products_by_ids(self, ids: List[str]) -> List[Dict[str, Any]]:
        """Get multiple products by IDs"""
        obj_ids = []
        str_ids = []
        for id in ids:
            try:
                obj_ids.append(ObjectId(id))
            except:
                str_ids.append(id)
        
        query = {"$or": []}
        if obj_ids:
            query["$or"].append({"_id": {"$in": obj_ids}})
        if str_ids:
            query["$or"].append({"id": {"$in": str_ids}})
        
        if not query["$or"]:
            return []
        
        cursor = self.products.find(query)
        return await cursor.to_list(length=len(ids))
    
    async def get_filter_options(self) -> Dict[str, List[str]]:
        """Get distinct filter values"""
        categories = await self.products.distinct("category")
        brands = await self.products.distinct("brand")
        colors = await self.products.distinct("color")
        genders = await self.products.distinct("gender")
        
        # Remove None/empty values
        return {
            "categories": [c for c in categories if c],
            "brands": [b for b in brands if b],
            "colors": [c for c in colors if c],
            "genders": [g for g in genders if g]
        }
    
    async def insert_product(self, product: Dict[str, Any]) -> str:
        """Insert a single product"""
        result = await self.products.insert_one(product)
        return str(result.inserted_id)
    
    async def insert_many_products(self, products: List[Dict[str, Any]]) -> List[str]:
        """Insert multiple products"""
        if not products:
            return []
        
        result = await self.products.insert_many(products)
        return [str(id) for id in result.inserted_ids]
    
    async def update_product(self, product_id: str, updates: Dict[str, Any]) -> bool:
        """Update a product"""
        try:
            obj_id = ObjectId(product_id)
            result = await self.products.update_one(
                {"_id": obj_id},
                {"$set": updates}
            )
            return result.modified_count > 0
        except:
            return False
    
    async def delete_product(self, product_id: str) -> bool:
        """Delete a product"""
        try:
            obj_id = ObjectId(product_id)
            result = await self.products.delete_one({"_id": obj_id})
            return result.deleted_count > 0
        except:
            return False
    
    async def count_products(self) -> int:
        """Get total product count"""
        return await self.products.count_documents({})
    
    async def close(self):
        """Close database connection"""
        self.client.close()