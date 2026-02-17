from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Request
from typing import Optional, List
import time
import numpy as np
from app.core.encoders import HybridEncoder
from app.services.vector_db import FaissVectorDB
from app.services.mongo_service import MongoService
from app.services.logging_service import LoggingStore
from app.models.product import ProductMatch
import asyncio
import aiohttp
from PIL import Image
import io

router = APIRouter()

# Initialize services (in production, use dependency injection)
encoder = HybridEncoder()
vector_db = FaissVectorDB(dim=512, index_path="data/faiss.index")
mongo = MongoService(uri="MONGODB_URI")
logger = LoggingStore()

@router.post("/match", response_model=List[ProductMatch])
async def match_products(
    request: Request,
    image: Optional[UploadFile] = File(None),
    imageUrl: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    brand: Optional[str] = Form(None),
    color: Optional[str] = Form(None),
    gender: Optional[str] = Form(None),
    minPrice: Optional[float] = Form(None),
    maxPrice: Optional[float] = Form(None),
    top_k: int = Form(10)
):
    start_time = time.time()
    
    # Log request
    logger.log_request(
        endpoint="/match",
        method="POST",
        ip=request.client.host,
        user_agent=request.headers.get("user-agent", "")
    )
    
    try:
        # Get image bytes
        image_bytes = None
        if image:
            image_bytes = await image.read()
        elif imageUrl:
            async with aiohttp.ClientSession() as session:
                async with session.get(imageUrl) as resp:
                    if resp.status != 200:
                        raise HTTPException(status_code=400, detail="Could not download image")
                    image_bytes = await resp.read()
        else:
            raise HTTPException(status_code=400, detail="No image provided")
        
        # Validate image
        try:
            img = Image.open(io.BytesIO(image_bytes))
            img.verify()  # Verify it's a valid image
        except:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Extract features
        query_embedding = encoder.encode_image(image_bytes)
        
        # Search in FAISS
        similar_ids = vector_db.search(query_embedding, k=top_k * 2)  # Get more for filtering
        
        if not similar_ids:
            logger.log({
                'endpoint': '/match',
                'status': 'no_results',
                'response_time_ms': (time.time() - start_time) * 1000
            })
            return []
        
        # Get product details from MongoDB
        product_ids = [id for id, _ in similar_ids]
        products = await mongo.get_products_by_ids(product_ids)
        
        # Create lookup dict
        product_map = {str(p['_id']): p for p in products}
        
        # Build filters
        filters = {}
        if category:
            filters['category'] = category
        if brand:
            filters['brand'] = brand
        if color:
            filters['color'] = color
        if gender:
            filters['gender'] = gender
        if minPrice is not None:
            filters['minPrice'] = minPrice
        if maxPrice is not None:
            filters['maxPrice'] = maxPrice
        
        # Apply filters and create results
        results = []
        for product_id, score in similar_ids:
            product = product_map.get(product_id)
            if not product:
                continue
            
            # Apply filters
            if filters.get('category') and product.get('category') != filters['category']:
                continue
            if filters.get('brand') and product.get('brand') != filters['brand']:
                continue
            if filters.get('color') and product.get('color') != filters['color']:
                continue
            if filters.get('gender') and product.get('gender') != filters['gender']:
                continue
            if filters.get('minPrice') and product.get('price', 0) < filters['minPrice']:
                continue
            if filters.get('maxPrice') and product.get('price', 0) > filters['maxPrice']:
                continue
            
            # Convert to ProductMatch
            product['_id'] = str(product['_id'])
            product['similarity'] = round(score, 3)
            results.append(ProductMatch(**product))
            
            if len(results) >= top_k:
                break
        
        # Log success
        logger.log({
            'endpoint': '/match',
            'status': 'success',
            'results_count': len(results),
            'filters': filters,
            'response_time_ms': (time.time() - start_time) * 1000
        })
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        logger.log_error('/match', str(e), traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/match/batch")
async def match_products_batch(
    request: Request,
    images: List[UploadFile] = File(...),
    top_k: int = 5
):
    """Batch processing for multiple images"""
    start_time = time.time()
    
    try:
        tasks = []
        for img in images[:10]:  # Limit batch size
            image_bytes = await img.read()
            tasks.append(asyncio.create_task(process_single_image(image_bytes, top_k)))
        
        results = await asyncio.gather(*tasks)
        
        logger.log({
            'endpoint': '/match/batch',
            'status': 'success',
            'batch_size': len(images),
            'response_time_ms': (time.time() - start_time) * 1000
        })
        
        return results
        
    except Exception as e:
        logger.log_error('/match/batch', str(e))
        raise HTTPException(status_code=500, detail=str(e))

async def process_single_image(image_bytes: bytes, top_k: int):
    """Process single image for batch endpoint"""
    query_embedding = encoder.encode_image(image_bytes)
    similar_ids = vector_db.search(query_embedding, k=top_k)
    
    results = []
    for product_id, score in similar_ids:
        product = await mongo.get_product(product_id)
        if product:
            product['_id'] = str(product['_id'])
            product['similarity'] = round(score, 3)
            results.append(product)
    
    return results