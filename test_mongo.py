# save as test_mongo.py in your project folder, then run: python test_mongo.py

from pymongo import MongoClient
from datetime import datetime

try:
    client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
    client.server_info()  # forces connection
    print("✅ Connected to MongoDB!")
    
    db = client["agridetect_db"]
    db["scan_history"].insert_one({
        "disease": "Test Brown Spot",
        "confidence": "91.2%",
        "scanned_at": datetime.utcnow()
    })
    print("✅ Test document inserted!")
    print("👉 Now check Compass — you should see agridetect_db")

except Exception as e:

    print(f"❌ Error: {e}")