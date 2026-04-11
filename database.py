from pymongo import MongoClient
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import os

client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/"))
db = client["agridetect_db"]

# Collections
scan_history = db["scan_history"]
users_col    = db["users"]

scan_history = db["scan_history"]
users_col    = db["users"]

# Auto delete scan records after 30 days
scan_history.create_index(
    "scanned_at",
    expireAfterSeconds=2592000
)


# ── User Functions ─────────────────────────────────────────────

def register_user(username, password, name, location=""):
    # Check if username already exists
    if users_col.find_one({"username": username}):
        return False, "Username already taken"
    
    users_col.insert_one({
        "username"  : username,
        "password"  : generate_password_hash(password),
        "name"      : name,
        "location"  : location,
        "created_at": datetime.utcnow()
    })
    return True, "Registered successfully"


def login_user(username, password):
    user = users_col.find_one({"username": username})
    if not user:
        return False, "Username not found"
    if not check_password_hash(user["password"], password):
        return False, "Wrong password"
    return True, {
        "username": user["username"],
        "name"    : user["name"],
        "location": user.get("location", "")
    }


def get_user_profile(username):
    return users_col.find_one({"username": username}, {"_id": 0, "password": 0})


def update_user_profile(username, name, location):
    users_col.update_one(
        {"username": username},
        {"$set": {"name": name, "location": location, "updated_at": datetime.utcnow()}}
    )


# ── Scan Functions ─────────────────────────────────────────────

def save_scan(disease, confidence, fertilizer, about, why, tips, symptoms, image_url="", username="guest"):
    doc = {
        "username"  : username,
        "disease"   : disease,
        "confidence": confidence,
        "fertilizer": fertilizer,
        "about"     : about,
        "why"       : why,
        "tips"      : tips,
        "symptoms"  : symptoms,
        "image_url" : image_url,
        "scanned_at": datetime.utcnow()
    }
    result = scan_history.insert_one(doc)
    return str(result.inserted_id)


def get_user_history(username="guest", limit=50):
    records = scan_history.find(
        {"username": username},
        {"_id": 0}
    ).sort("scanned_at", -1).limit(limit)
    return list(records)


def delete_user_scan(username, scanned_at_str):
    scan_history.delete_one({"username": username, "scanned_at": scanned_at_str})


def clear_user_history(username):
    scan_history.delete_many({"username": username})


def get_user_stats(username):
    records = list(scan_history.find({"username": username}, {"_id": 0}))
    total    = len(records)
    healthy  = sum(1 for r in records if "healthy" in r["disease"].lower())
    diseased = total - healthy
    avg_conf = round(
        sum(float(r["confidence"].replace("%","")) for r in records) / total, 1
    ) if total > 0 else 0
    return {
        "total"   : total,
        "healthy" : healthy,
        "diseased": diseased,
        "avg_conf": avg_conf
    }