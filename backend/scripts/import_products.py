import asyncio
import json
import aiohttp
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

async def import_products():
    # Connect to MongoDB
    client = AsyncIOMotorClient(os.getenv('MONGODB_URI'))
    db = client['visual_matcher']
    collection = db['products']
    
    # Clear existing
    await collection.delete_many({})
    
    products = json.loads("""
[
  {
    "name": "Classic White T-shirt",
    "category": "T-shirt",
    "brand": "H&M",
    "color": "White",
    "gender": "Unisex",
    "price": 799,
    "imageUrl": "https://raw.githubusercontent.com/Snehaghosh29/sneha-visual-matcher/main/tshirt1.jpg",
    "metadata": {
      "material": "Cotton",
      "sleeve": "Short",
      "fit": "Regular",
      "pattern": "Solid"
    }
  },
  {
    "name": "Graphic Oversized Tee",
    "category": "T-shirt",
    "brand": "Zara",
    "color": "Black",
    "gender": "Unisex",
    "price": 1299,
    "imageUrl": "https://raw.githubusercontent.com/Snehaghosh29/sneha-visual-matcher/main/tshirt2.jpg",
    "metadata": {
      "material": "Polyester",
      "sleeve": "Short",
      "fit": "Oversized",
      "pattern": "Printed"
    }
  }
  
]
""")
    
    # Insert products
    result = await collection.insert_many(products)
    print(f"Inserted {len(result.inserted_ids)} products")
    
    # Create indexes
    await collection.create_index([("name", 1)])
    await collection.create_index([("category", 1)])
    await collection.create_index([("brand", 1)])
    await collection.create_index([("color", 1)])
    await collection.create_index([("gender", 1)])
    await collection.create_index([("price", 1)])
    
    print("Indexes created")
    client.close()

if __name__ == "__main__":
    asyncio.run(import_products())
