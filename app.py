from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from dotenv import load_dotenv
from database import (save_scan, get_user_history, get_user_profile,
                      update_user_profile, register_user, login_user,
                      clear_user_history, get_user_stats)
import os, io, uuid
import numpy as np
import tensorflow as tf
from PIL import Image, ImageStat
from scipy.ndimage import convolve
from groq import Groq
import requests

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "agridetect-secret-2026")

client_groq     = Groq(api_key=os.getenv("GROQ_API"))
WEATHER_API_KEY = os.getenv("WEATHER_API")

# ── Load Model ────────────────────────────────────────────────
print("Loading MobileNetV3 model...")
model = tf.keras.models.load_model("rice_model_v3.keras")
print("✅ MobileNetV3 model loaded")

# ── Disease Info ──────────────────────────────────────────────
DISEASE_INFO = {
    "Bacterial Leaf Blight": {
        "fertilizer": "Streptomycin Spray",
        "about"     : "Bacterial Leaf Blight is a major disease that causes wilting and death of leaves and stems in rice crops.",
        "why"       : "Triggered by bacteria Xanthomonas oryzae entering through wounds, spreading quickly during heavy rain and flooding.",
        "tips"      : "Use disease-free seeds, sanitize farm equipment regularly, and remove infected plant debris immediately.",
        "symptoms"  : ["Yellow to white stripes along leaf margins","Leaves turn yellow and dry from tips","Wilting of leaves and seedlings","Milky or opaque droplets on young leaves in morning","Leaves roll inward and dry out"]
    },
    "Brown Spot": {
        "fertilizer": "Potassium Fertilizer + Mancozeb Spray",
        "about"     : "Brown spot appears as small oval to dark brown lesions on leaves, reducing crop yield significantly.",
        "why"       : "Caused by fungus Bipolaris oryzae, heavily prevalent in nutrient-deficient and poorly drained soils.",
        "tips"      : "Ensure balanced soil nutrition, apply adequate potassium, and treat seeds before sowing.",
        "symptoms"  : ["Small oval or circular brown spots on leaves","Spots have yellow halo around brown center","Spots appear on leaf blades and leaf sheaths","Severe infection causes leaves to turn brown","Seeds may also show brown discoloration"]
    },
    "Healthy Rice Leaf": {
        "fertilizer": "No treatment needed",
        "about"     : "The plant is perfectly healthy with no signs of fungal, bacterial, or viral infections.",
        "why"       : "Optimal environmental conditions, good soil quality, and proper farming practices.",
        "tips"      : "Continue your current watering schedule, maintain regular weeding, and keep monitoring for early disease signs.",
        "symptoms"  : ["Leaves are uniformly bright green","No spots, lesions or discoloration","Leaf edges are smooth and intact","Plant stands upright with no wilting","No unusual odor or pest presence"]
    },
    "Leaf Blast": {
        "fertilizer": "Tricyclazole Fungicide",
        "about"     : "Leaf Blast is one of the most destructive diseases of rice worldwide, affecting leaves, nodes, and panicles.",
        "why"       : "Caused by fungus Magnaporthe oryzae, thriving in high humidity and prolonged leaf wetness.",
        "tips"      : "Avoid excessive nitrogen fertilizer, plant resistant varieties, and maintain proper field spacing.",
        "symptoms"  : ["Diamond or spindle-shaped lesions on leaves","Spots have gray or white center with brown border","Lesions may have yellow halo","Affected areas dry out and die","Nodes turn black and break easily"]
    },
    "Leaf scald": {
        "fertilizer": "Copper Fungicide Spray",
        "about"     : "Leaf scald causes large zonate lesions on leaves, starting from the tips, reducing photosynthesis.",
        "why"       : "Caused by fungus Microdochium oryzae, common in high rainfall and high humidity conditions.",
        "tips"      : "Improve drainage, avoid water stress, and apply fungicide at early infection stage.",
        "symptoms"  : ["Large elongated lesions starting from leaf tips","Alternating light tan and dark brown bands","Affected area looks scalded or burned","Lesions spread from tip toward leaf base","Leaves dry out rapidly from tip downward"]
    },
    "Narrow Brown Leaf Spot": {
        "fertilizer": "Propiconazole Fungicide",
        "about"     : "Narrow Brown Leaf Spot causes small, narrow brown streaks on leaves reducing overall plant health.",
        "why"       : "Caused by fungus Cercospora janseana, spreading rapidly in warm and humid conditions.",
        "tips"      : "Use certified disease-free seeds, apply foliar fungicide, and avoid over-irrigation.",
        "symptoms"  : ["Narrow brown linear streaks on leaves","Streaks run parallel to leaf veins","Spots are very thin and elongated","Multiple streaks may merge together","Leaves turn yellow where streaks are dense"]
    },
    "Rice Hispa": {
        "fertilizer": "Chlorpyrifos Insecticide",
        "about"     : "Rice Hispa is an insect pest that scrapes the upper surface of leaf blades leaving white streaks.",
        "why"       : "Caused by the beetle Dicladispa armigera, thriving during the wet season and dense planting.",
        "tips"      : "Clip and destroy affected leaves, avoid dense planting, and apply insecticide at early stage.",
        "symptoms"  : ["White irregular streaks running along the leaf","Transparent or blister-like patches on leaves","Small beetles visible on the underside of leaves","Leaves turn whitish and wither","Damage more visible in young crop stage"]
    },
    "Sheath Blight": {
        "fertilizer": "Hexaconazole Fungicide",
        "about"     : "Sheath Blight causes oval or irregular greenish-grey lesions on the leaf sheath near water level.",
        "why"       : "Caused by fungus Rhizoctonia solani, thriving in high humidity and dense crop canopy conditions.",
        "tips"      : "Avoid excessive nitrogen, maintain proper spacing, drain fields periodically, and apply fungicide early.",
        "symptoms"  : ["Oval or irregular lesions on leaf sheath near waterline","Lesions are greenish-grey with brown margins","White cotton-like fungal growth visible","Lesions spread upward to upper leaves","Infected tillers lodge or fall over"]
    },
}

CLASS_NAMES = sorted(DISEASE_INFO.keys())
IMG_SIZE    = (224, 224)

# ── Helper: current user ──────────────────────────────────────
def current_user():
    return session.get("username", "guest")

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Image Validation ──────────────────────────────────────────
def validate_image(img):
    width, height = img.size
    if width < 100 or height < 100:
        return False, "Image is too small. Please upload a clear close-up photo of the rice leaf."
    gray       = img.convert('L')
    gray_array = np.array(gray, dtype=np.float32)
    kernel     = np.array([[0,-1,0],[-1,4,-1],[0,-1,0]])
    lap        = convolve(gray_array, kernel)
    if lap.var() < 80:
        return False, "Image appears blurry. Please upload a sharp clear photo."
    stat       = ImageStat.Stat(img.convert('L'))
    brightness = stat.mean[0]
    if brightness < 30:
        return False, "Image is too dark. Please take the photo in good natural daylight."
    if brightness > 240:
        return False, "Image is too bright or overexposed."
    rgb = np.array(img.convert('RGB'))
    r, g, b     = rgb[:,:,0], rgb[:,:,1], rgb[:,:,2]
    green_mask  = (g.astype(int) - r.astype(int) > 10) & (g.astype(int) - b.astype(int) > 10)
    yellow_mask = (r.astype(int) > 100) & (g.astype(int) > 80)  & (b.astype(int) < 100)
    brown_mask  = (r.astype(int) > 80)  & (g.astype(int) > 50)  & (b.astype(int) < 60)
    total_px    = width * height
    plant_pct   = (green_mask.sum() + yellow_mask.sum()*0.5 + brown_mask.sum()*0.3) / total_px * 100
    if plant_pct < 8:
        return False, "No plant leaf detected. Please upload a clear photo of a rice leaf only."
    return True, ""


# ── Auth Routes ───────────────────────────────────────────────
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data     = request.json
        ok, msg  = register_user(
            username = data["username"],
            password = data["password"],
            name     = data["name"],
            location = data.get("location", "")
        )
        return jsonify({"success": ok, "message": msg})
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data    = request.json
        ok, res = login_user(data["username"], data["password"])
        if ok:
            session["username"] = res["username"]
            session["name"]     = res["name"]
            session["location"] = res["location"]
            return jsonify({"success": True, "name": res["name"]})
        return jsonify({"success": False, "message": res})
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/api/me")
def api_me():
    if "username" not in session:
        return jsonify({"logged_in": False})
    return jsonify({
        "logged_in": True,
        "username" : session["username"],
        "name"     : session.get("name", "Farmer"),
        "location" : session.get("location", "")
    })


# ── Page Routes ───────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/weather-page")
def weather_page():
    return render_template("weather.html")

@app.route("/history")
def history():
    return render_template("history.html")

@app.route("/settings")
def settings():
    return render_template("settings.html")

@app.route("/market")
def market():
    return render_template("market.html")

@app.route("/shops")
def shops():
    return render_template("shops.html")


# ── Predict Route ─────────────────────────────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    file = request.files.get("image")
    if not file:
        return jsonify({"error": "No image uploaded"}), 400
    try:
        img_bytes = file.read()
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")

        is_valid, error_msg = validate_image(img)
        if not is_valid:
            return jsonify({
                "error": "invalid_image", "message": error_msg,
                "tips": ["📸 Take the photo in natural daylight",
                         "🍃 Make sure the rice leaf fills most of the frame",
                         "🔍 Hold the camera steady to avoid blur",
                         "🌿 Place the leaf flat on a plain background",
                         "🌾 Only upload images of rice plant leaves"]
            }), 422

        img_resized = img.resize(IMG_SIZE)
        img_array   = np.array(img_resized, dtype=np.float32)
        img_array   = tf.keras.applications.mobilenet_v3.preprocess_input(img_array)
        img_array   = np.expand_dims(img_array, axis=0)

        predictions     = model.predict(img_array, verbose=0)
        predicted_index = int(np.argmax(predictions[0]))
        confidence      = float(np.max(predictions[0])) * 100

        if confidence < 45:
            return jsonify({
                "error": "invalid_image",
                "message": f"Low confidence ({confidence:.1f}%). Please use a clearer image.",
                "tips": ["📸 Take the photo in natural daylight",
                         "🍃 Make sure the rice leaf fills most of the frame"]
            }), 422

        predicted_class = CLASS_NAMES[predicted_index]
        info = DISEASE_INFO[predicted_class]

        # ── Save image ────────────────────────────────
        filename  = f"{uuid.uuid4().hex}.jpg"
        save_path = os.path.join("static", "uploads", filename)
        os.makedirs(os.path.join("static", "uploads"), exist_ok=True)
        img.save(save_path, "JPEG", quality=85)
        image_url = f"/static/uploads/{filename}"

        # ── Save to MongoDB ───────────────────────────
        try:
            inserted_id = save_scan(
                disease    = predicted_class,
                confidence = f"{confidence:.1f}%",
                fertilizer = info["fertilizer"],
                about      = info["about"],
                why        = info["why"],
                tips       = info["tips"],
                symptoms   = info["symptoms"],
                image_url  = image_url,
                username   = current_user()
            )
            print(f"✅ Saved! ID: {inserted_id} | User: {current_user()}")
        except Exception as db_err:
            print(f"❌ MongoDB save FAILED: {db_err}")

        return jsonify({
            "disease"   : predicted_class,
            "fertilizer": info["fertilizer"],
            "confidence": f"{confidence:.1f}%",
            "about"     : info["about"],
            "why"       : info["why"],
            "tips"      : info["tips"],
            "symptoms"  : info["symptoms"],
            "image_url" : image_url,
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── History API ───────────────────────────────────────────────
@app.route("/api/history")
def api_history():
    username = current_user()
    records  = get_user_history(username, limit=50)
    for r in records:
        if "scanned_at" in r:
            r["scanned_at"] = r["scanned_at"].strftime("%d %b %Y, %I:%M %p")
    return jsonify(records)


@app.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    clear_user_history(current_user())
    return jsonify({"status": "cleared"})


@app.route("/api/stats")
def api_stats():
    return jsonify(get_user_stats(current_user()))


@app.route("/api/profile", methods=["GET", "POST"])
def api_profile():
    if request.method == "POST":
        data = request.json
        update_user_profile(current_user(), data["name"], data["location"])
        session["name"]     = data["name"]
        session["location"] = data["location"]
        return jsonify({"success": True})
    return jsonify(get_user_profile(current_user()) or {})


# ── Chat Route ────────────────────────────────────────────────
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data             = request.json
        messages         = data.get("messages", [])
        detected_disease = data.get("detectedDisease", "")
        language         = data.get("language", "English")
        system_prompt    = f"""You are a rice leaf disease expert assistant.
          {f'The app detected: {detected_disease}.' if detected_disease else ''}
          IMPORTANT: Always reply in {language} language only.
          Give short, practical farming advice."""
        response = client_groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=1000,
            messages=[{"role": "system", "content": system_prompt}, *messages]
        )
        return jsonify({"reply": response.choices[0].message.content})
    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}"}), 500


# ── Weather Route ─────────────────────────────────────────────
@app.route("/weather")
def weather():
    try:
        lat = request.args.get("lat", "17.3850")
        lon = request.args.get("lon", "78.4867")
        current      = requests.get(f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric").json()
        uv           = requests.get(f"https://api.openweathermap.org/data/2.5/uvi?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}").json()
        forecast_raw = requests.get(f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric&cnt=56").json()
        from datetime import datetime, timezone
        seen_days = {}
        for item in forecast_raw.get("list", []):
            dt      = datetime.fromtimestamp(item["dt"], tz=timezone.utc)
            day_key = dt.strftime("%Y-%m-%d")
            if day_key not in seen_days:
                seen_days[day_key] = {
                    "date": day_key, "day_name": dt.strftime("%a"),
                    "emoji_code": item["weather"][0]["main"],
                    "condition" : item["weather"][0]["description"].title(),
                    "temp_max"  : item["main"]["temp_max"],
                    "temp_min"  : item["main"]["temp_min"],
                    "rain_chance": round(item.get("pop", 0) * 100),
                }
            else:
                seen_days[day_key]["temp_max"]    = max(seen_days[day_key]["temp_max"], item["main"]["temp_max"])
                seen_days[day_key]["temp_min"]    = min(seen_days[day_key]["temp_min"], item["main"]["temp_min"])
                seen_days[day_key]["rain_chance"] = max(seen_days[day_key]["rain_chance"], round(item.get("pop", 0) * 100))
        return jsonify({
            "city"       : current.get("name", "Your Location"),
            "temp"       : round(current["main"]["temp"]),
            "feels_like" : round(current["main"]["feels_like"]),
            "humidity"   : current["main"]["humidity"],
            "condition"  : current["weather"][0]["description"].title(),
            "wind_speed" : round(current["wind"]["speed"] * 3.6),
            "rain_chance": round(forecast_raw["list"][0].get("pop", 0) * 100),
            "uv_index"   : round(uv.get("value", 0)),
            "forecast"   : list(seen_days.values())[:7],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)