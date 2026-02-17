from fastapi import APIRouter, HTTPException
from app.services.mongo_service import MongoService
from app.models.product import FilterOptions

router = APIRouter()
mongo = MongoService(uri="MONGODB_URI")

@router.get("/filters", response_model=FilterOptions)
async def get_filters():
    try:
        options = await mongo.get_filter_options()
        return FilterOptions(**options)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/categories")
async def get_categories():
    try:
        categories = await mongo.products.distinct("category")
        return {"categories": [c for c in categories if c]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/brands")
async def get_brands():
    """Get unique brands"""
    try:
        brands = await mongo.products.distinct("brand")
        return {"brands": [b for b in brands if b]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))