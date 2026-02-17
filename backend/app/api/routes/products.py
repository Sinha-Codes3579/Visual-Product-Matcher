from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.services.mongo_service import MongoService
from app.models.product import Product, ProductCreate

router = APIRouter()
mongo = MongoService(uri="MONGODB_URI")

@router.get("/products", response_model=List[Product])
async def get_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    category: Optional[str] = None,
    brand: Optional[str] = None
):
    try:
        query = {}
        if category:
            query["category"] = category
        if brand:
            query["brand"] = brand
        
        cursor = mongo.products.find(query).skip(skip).limit(limit)
        products = await cursor.to_list(length=limit)
        
        # Convert ObjectId to string
        for p in products:
            p["_id"] = str(p["_id"])
        
        return products
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    """Get single product by ID"""
    try:
        product = await mongo.get_product(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        product["_id"] = str(product["_id"])
        return product
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/products", response_model=Product)
async def create_product(product: ProductCreate):
    """Create new product"""
    try:
        product_dict = product.dict()
        product_id = await mongo.insert_product(product_dict)
        
        created = await mongo.get_product(product_id)
        created["_id"] = str(created["_id"])
        return created
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/products/{product_id}")
async def update_product(product_id: str, updates: dict):
    """Update product"""
    try:
        success = await mongo.update_product(product_id, updates)
        if not success:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"message": "Product updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/products/{product_id}")
async def delete_product(product_id: str):
    """Delete product"""
    try:
        success = await mongo.delete_product(product_id)
        if not success:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"message": "Product deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))