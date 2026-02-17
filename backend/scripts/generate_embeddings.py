import asyncio
import numpy as np
from motor.motor_asyncio import AsyncIOMotorClient
import aiohttp
import io
from PIL import Image
import os
from dotenv import load_dotenv
import sys
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.encoders import HybridEncoder
from app.services.vector_db import FaissVectorDB

load_dotenv()

async def generate_all_embeddings():
    # Connect to MongoDB
    client = AsyncIOMotorClient(os.getenv('MONGODB_URI'))
    db = client['visual_matcher']
    collection = db['products']
    
    # Initialize encoder and vector DB
    print("🔄 Initializing Hybrid Encoder...")
    encoder = HybridEncoder()
    print("🔄 Initializing FAISS Vector DB...")
    vector_db = FaissVectorDB(dim=512, index_path="data/faiss.index")
    
    # Get all products
    cursor = collection.find()
    products = await cursor.to_list(length=1000)
    
    print(f"✅ Found {len(products)} products")
    
    # Check which products already have embeddings
    products_with_embeddings = await collection.count_documents({"embedding": {"$exists": True}})
    print(f"📊 Products with embeddings: {products_with_embeddings}")
    print(f"📊 Products missing embeddings: {len(products) - products_with_embeddings}")
    
    # Process in batches
    batch_size = 5  # Smaller batch size to avoid rate limiting
    total_processed = 0
    failed = 0
    start_time = time.time()
    
    for i in range(0, len(products), batch_size):
        batch = products[i:i+batch_size]
        items = []
        
        for product in batch:
            try:
                if product.get('embedding'):
                    print(f"⏭️ Skipping {product.get('name')} - already has embedding")
                    continue
                
                # Download image
                async with aiohttp.ClientSession() as session:
                    async with session.get(product['imageUrl'], timeout=10) as resp:
                        if resp.status == 200:
                            image_bytes = await resp.read()
                            
                            # Generate embedding
                            embedding = encoder.encode_image(image_bytes)
                            
                            # Store in vector DB
                            product_id = str(product['_id'])
                            items.append((product_id, embedding))
                            
                            # Also save to MongoDB
                            await collection.update_one(
                                {"_id": product['_id']},
                                {"$set": {"embedding": embedding.tolist()}}
                            )
                            
                            total_processed += 1
                            progress = (total_processed / (len(products) - products_with_embeddings)) * 100
                            print(f"✅ {progress:.1f}% - Processed: {product.get('name')}")
                            
                            # Small delay to avoid rate limiting
                            await asyncio.sleep(0.5)
                        else:
                            print(f"❌ Failed to download image for {product.get('name')} - HTTP {resp.status}")
                            failed += 1
                            
            except asyncio.TimeoutError:
                print(f"⏰ Timeout downloading {product.get('name')}")
                failed += 1
            except Exception as e:
                print(f"❌ Error processing {product.get('name')}: {str(e)}")
                failed += 1
        
        # Batch insert into FAISS
        if items:
            vector_db.upsert_batch(items)
            print(f"📦 Batch {i//batch_size + 1}: Added {len(items)} vectors to FAISS")
        
        # Save FAISS index periodically
        if (i + batch_size) % 20 == 0 or (i + batch_size) >= len(products):
            vector_db.save("data/faiss.index")
            print(f"💾 Saved FAISS index at {i + batch_size}/{len(products)} products")
    
    # Final save
    vector_db.save("data/faiss.index")
    
    elapsed_time = time.time() - start_time
    print("\n" + "="*50)
    print(f"🎯 Embedding Generation Complete!")
    print(f"✅ Successfully processed: {total_processed} products")
    print(f"❌ Failed: {failed} products")
    print(f"⏱️ Time taken: {elapsed_time:.2f} seconds")
    print(f"📊 Total vectors in FAISS: {vector_db.get_total_count()}")
    print("="*50)
    
    client.close()

async def generate_embedding_for_single_product(product_id: str):
    """Generate embedding for a single product by ID"""
    client = AsyncIOMotorClient(os.getenv('MONGODB_URI'))
    db = client['visual_matcher']
    collection = db['products']
    
    from bson import ObjectId
    
    try:
        product = await collection.find_one({"_id": ObjectId(product_id)})
        if not product:
            print(f"❌ Product with ID {product_id} not found")
            return
        
        encoder = HybridEncoder()
        
        # Download image
        async with aiohttp.ClientSession() as session:
            async with session.get(product['imageUrl'], timeout=10) as resp:
                if resp.status == 200:
                    image_bytes = await resp.read()
                    
                    # Generate embedding
                    embedding = encoder.encode_image(image_bytes)
                    
                    # Save to MongoDB
                    await collection.update_one(
                        {"_id": product['_id']},
                        {"$set": {"embedding": embedding.tolist()}}
                    )
                    
                    print(f"✅ Generated embedding for {product.get('name')}")
                    
                    # Update FAISS
                    vector_db = FaissVectorDB(dim=512, index_path="data/faiss.index")
                    vector_db.upsert(str(product['_id']), embedding)
                    vector_db.save("data/faiss.index")
                    
                else:
                    print(f"❌ Failed to download image")
                    
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        client.close()

async def check_embedding_status():
    """Check status of embeddings in database"""
    client = AsyncIOMotorClient(os.getenv('MONGODB_URI'))
    db = client['visual_matcher']
    collection = db['products']
    
    total = await collection.count_documents({})
    with_embeddings = await collection.count_documents({"embedding": {"$exists": True}})
    without_embeddings = total - with_embeddings
    
    print("\n📊 Embedding Status:")
    print(f"   Total products: {total}")
    print(f"   With embeddings: {with_embeddings}")
    print(f"   Without embeddings: {without_embeddings}")
    
    if without_embeddings > 0:
        print("\n🔍 Products missing embeddings:")
        cursor = collection.find({"embedding": {"$exists": False}}).limit(10)
        async for product in cursor:
            print(f"   - {product.get('name')} ({product.get('_id')})")
    
    client.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate embeddings for products')
    parser.add_argument('--product-id', type=str, help='Generate embedding for single product ID')
    parser.add_argument('--check', action='store_true', help='Check embedding status')
    
    args = parser.parse_args()
    
    if args.check:
        asyncio.run(check_embedding_status())
    elif args.product_id:
        asyncio.run(generate_embedding_for_single_product(args.product_id))
    else:
        asyncio.run(generate_all_embeddings())
