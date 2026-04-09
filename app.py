from flask import Flask, render_template, request, jsonify

from dotenv import load_dotenv   # ✅ CORRECT IMPORT
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing import image
from PIL import Image, ImageStat
import io
from scipy.ndimage import convolve
from groq import Groq
import requests

# Load environment variables
load_dotenv()

app = Flask(__name__)  # ONLY ONE TIME

# API Keys
client = Groq(api_key=os.getenv("GROQ_API"))
WEATHER_API_KEY = os.getenv("WEATHER_API")

# ── Load Model ────────────────────────────────────────────────
print("Loading MobileNetV3 model...")
model = tf.keras.models.load_model("rice_model_v3.keras")
print("✅ MobileNetV3 model loaded")

# ── Class Info ────────────────────────────────────────────────
DISEASE_INFO = {
    "Bacterial Leaf Blight": {
        "fertilizer": "Streptomycin Spray",
        "about"     : "Bacterial Leaf Blight is a major disease that causes wilting and death of leaves and stems in rice crops.",
        "why"       : "Triggered by bacteria Xanthomonas oryzae entering through wounds, spreading quickly during heavy rain and flooding.",
        "tips"      : "Use disease-free seeds, sanitize farm equipment regularly, and remove infected plant debris immediately."
    },
    "Brown Spot": {
        "fertilizer": "Potassium Fertilizer + Mancozeb Spray",
        "about"     : "Brown spot appears as small oval to dark brown lesions on leaves, reducing crop yield significantly.",
        "why"       : "Caused by fungus Bipolaris oryzae, heavily prevalent in nutrient-deficient and poorly drained soils.",
        "tips"      : "Ensure balanced soil nutrition, apply adequate potassium, and treat seeds before sowing."
    },
    "Healthy Rice Leaf": {
        "fertilizer": "No treatment needed",
        "about"     : "The plant is perfectly healthy with no signs of fungal, bacterial, or viral infections.",
        "why"       : "Optimal environmental conditions, good soil quality, and proper farming practices.",
        "tips"      : "Continue your current watering schedule, maintain regular weeding, and keep monitoring for early disease signs."
    },
    "Leaf Blast": {
        "fertilizer": "Tricyclazole Fungicide",
        "about"     : "Leaf Blast is one of the most destructive diseases of rice worldwide, affecting leaves, nodes, and panicles.",
        "why"       : "Caused by fungus Magnaporthe oryzae, thriving in high humidity and prolonged leaf wetness.",
        "tips"      : "Avoid excessive nitrogen fertilizer, plant resistant varieties, and maintain proper field spacing."
    },
    "Leaf scald": {
        "fertilizer": "Copper Fungicide Spray",
        "about"     : "Leaf scald causes large zonate lesions on leaves, starting from the tips, reducing photosynthesis.",
        "why"       : "Caused by fungus Microdochium oryzae, common in high rainfall and high humidity conditions.",
        "tips"      : "Improve drainage, avoid water stress, and apply fungicide at early infection stage."
    },
    "Narrow Brown Leaf Spot": {
        "fertilizer": "Propiconazole Fungicide",
        "about"     : "Narrow Brown Leaf Spot causes small, narrow brown streaks on leaves reducing overall plant health.",
        "why"       : "Caused by fungus Cercospora janseana, spreading rapidly in warm and humid conditions.",
        "tips"      : "Use certified disease-free seeds, apply foliar fungicide, and avoid over-irrigation."
    },
    "Rice Hispa": {
        "fertilizer": "Chlorpyrifos Insecticide",
        "about"     : "Rice Hispa is an insect pest that scrapes the upper surface of leaf blades leaving white streaks.",
        "why"       : "Caused by the beetle Dicladispa armigera, thriving during the wet season and dense planting.",
        "tips"      : "Clip and destroy affected leaves, avoid dense planting, and apply insecticide at early stage."
    },
    "Sheath Blight": {
        "fertilizer": "Hexaconazole Fungicide",
        "about"     : "Sheath Blight causes oval or irregular greenish-grey lesions on the leaf sheath near water level.",
        "why"       : "Caused by fungus Rhizoctonia solani, thriving in high humidity and dense crop canopy conditions.",
        "tips"      : "Avoid excessive nitrogen, maintain proper spacing, drain fields periodically, and apply fungicide early."
    },
}

CLASS_NAMES = sorted(DISEASE_INFO.keys())
print(f"Classes ({len(CLASS_NAMES)}): {CLASS_NAMES}")

IMG_SIZE = (224, 224)

# ── Image Validation ──────────────────────────────────────
def validate_image(img):
    width, height = img.size

    # ── Too small ──
    if width < 100 or height < 100:
        return False, "Image is too small. Please upload a clear close-up photo of the rice leaf (minimum 100x100 pixels)."

    # ── Blur check using Laplacian variance ──
    gray       = img.convert('L')
    gray_array = np.array(gray, dtype=np.float32)
    kernel     = np.array([[0,-1,0],[-1,4,-1],[0,-1,0]])
    lap        = convolve(gray_array, kernel)
    blur_score = lap.var()

    if blur_score < 80:
        return False, "Image appears blurry or out of focus. Please upload a sharp clear photo of the rice leaf in good lighting."

    # ── Brightness check ──
    stat       = ImageStat.Stat(img.convert('L'))
    brightness = stat.mean[0]

    if brightness < 30:
        return False, "Image is too dark. Please take the photo in good natural daylight."

    if brightness > 240:
        return False, "Image is too bright or overexposed. Avoid direct flash or strong sunlight directly on the leaf."

    # ── Green / plant content check ──
    rgb = np.array(img.convert('RGB'))
    r, g, b = rgb[:,:,0], rgb[:,:,1], rgb[:,:,2]

    green_mask  = (g.astype(int) - r.astype(int) > 10) & (g.astype(int) - b.astype(int) > 10)
    yellow_mask = (r.astype(int) > 100) & (g.astype(int) > 80)  & (b.astype(int) < 100)
    brown_mask  = (r.astype(int) > 80)  & (g.astype(int) > 50)  & (b.astype(int) < 60)

    total_px  = width * height
    plant_pct = (green_mask.sum() + yellow_mask.sum() * 0.5 + brown_mask.sum() * 0.3) / total_px * 100

    if plant_pct < 8:
        return False, "No plant leaf detected. Please upload a clear photo of a rice leaf only. Avoid screenshots, random images or non-plant photos."

    return True, ""

# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login")
def login():
    return render_template("login.html")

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
# ── Predict Route ─────────────────────────────────────────────
@app.route("/predict", methods=["POST"])
def predict():
    file = request.files.get("image")
    if not file:
        return jsonify({"error": "No image uploaded"}), 400
    try:
        img_bytes = file.read()
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")

        # ── Validate image first ──
        is_valid, error_msg = validate_image(img)
        if not is_valid:
            return jsonify({
                "error"  : "invalid_image",
                "message": error_msg,
                "tips"   : [
                    "📸 Take the photo in natural daylight",
                    "🍃 Make sure the rice leaf fills most of the frame",
                    "🔍 Hold the camera steady to avoid blur",
                    "🌿 Place the leaf flat on a plain background",
                    "🌾 Only upload images of rice plant leaves"
                ]
            }), 422

        # ── Preprocess ──
        img_resized = img.resize(IMG_SIZE)
        img_array = np.array(img_resized, dtype=np.float32)
        img_array = tf.keras.applications.mobilenet_v3.preprocess_input(img_array)
        img_array = np.expand_dims(img_array, axis=0)
        # If your model includes preprocessing layer leave as is,
        # otherwise uncomment below line:
        # img_array = img_array / 255.0

        # ── Predict ──
        predictions     = model.predict(img_array, verbose=0)
        predicted_index = int(np.argmax(predictions[0]))
        confidence      = float(np.max(predictions[0])) * 100

        # ── Low confidence = likely wrong image ──
        if confidence < 45:
            return jsonify({
                "error"  : "invalid_image",
                "message": f"AI could not confidently identify a rice leaf disease (confidence: {confidence:.1f}%). The image may not be a rice leaf or photo quality may be poor.",
                "tips"   : [
                    "📸 Take the photo in natural daylight",
                    "🍃 Make sure the rice leaf fills most of the frame",
                    "🔍 Hold the camera steady to avoid blur",
                    "🌿 Place the leaf flat on a plain white background",
                    "🌾 Only upload images of rice plant leaves"
                ]
            }), 422

        predicted_class = CLASS_NAMES[predicted_index]
        info = DISEASE_INFO[predicted_class]

        return jsonify({
            "disease"   : predicted_class,
            "fertilizer": info["fertilizer"],
            "confidence": f"{confidence:.1f}%",
            "about"     : info["about"],
            "why"       : info["why"],
            "tips"      : info["tips"],
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── Chatbot Route ─────────────────────────────────────────────
# ✅ Change your /chat route to:
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json
        messages = data.get("messages", [])
        detected_disease = data.get("detectedDisease", "")

        language = data.get("language", "English")
        system_prompt = f"""You are a rice leaf disease expert assistant.
          {f'The app detected: {detected_disease}.' if detected_disease else ''}
          IMPORTANT: Always reply in {language} language only.
          Give short, practical farming advice."""
        
        

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",  # free & powerful
            max_tokens=1000,
            messages=[
                {"role": "system", "content": system_prompt},
                *messages
            ]
        )
        return jsonify({"reply": response.choices[0].message.content})

    except Exception as e:
        print(f"CHAT ERROR: {e}")
        return jsonify({"reply": f"Error: {str(e)}"}), 500
# ... your existing /chat route above ...

# ✅ ADD THIS new route here
@app.route("/weather")
def weather():
    try:
        lat = request.args.get("lat", "17.3850")
        lon = request.args.get("lon", "78.4867")

        current = requests.get(
            f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric"
        ).json()

        uv = requests.get(
            f"https://api.openweathermap.org/data/2.5/uvi?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}"
        ).json()

        # ✅ Fetch 7-day forecast (daily) — requires One Call API 3.0 or use forecast/daily
        forecast_raw = requests.get(
            f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric&cnt=56"
        ).json()

        # Group by day (forecast gives 3-hour slots, pick 1 per day)
        from datetime import datetime, timezone
        seen_days = {}
        for item in forecast_raw.get("list", []):
            dt = datetime.fromtimestamp(item["dt"], tz=timezone.utc)
            day_key = dt.strftime("%Y-%m-%d")
            if day_key not in seen_days:
                seen_days[day_key] = {
                    "date": day_key,
                    "day_name": dt.strftime("%a"),
                    "emoji_code": item["weather"][0]["main"],
                    "condition": item["weather"][0]["description"].title(),
                    "temp_max": item["main"]["temp_max"],
                    "temp_min": item["main"]["temp_min"],
                    "rain_chance": round(item.get("pop", 0) * 100),
                }
            else:
                # Update max/min across the day
                seen_days[day_key]["temp_max"] = max(seen_days[day_key]["temp_max"], item["main"]["temp_max"])
                seen_days[day_key]["temp_min"] = min(seen_days[day_key]["temp_min"], item["main"]["temp_min"])
                seen_days[day_key]["rain_chance"] = max(seen_days[day_key]["rain_chance"], round(item.get("pop", 0) * 100))

        forecast_7 = list(seen_days.values())[:7]

        return jsonify({
            "city"       : current.get("name", "Your Location"),
            "temp"       : round(current["main"]["temp"]),
            "feels_like" : round(current["main"]["feels_like"]),
            "humidity"   : current["main"]["humidity"],
            "condition"  : current["weather"][0]["description"].title(),
            "wind_speed" : round(current["wind"]["speed"] * 3.6),
            "rain_chance": round(forecast_raw["list"][0].get("pop", 0) * 100),
            "uv_index"   : round(uv.get("value", 0)),
            "forecast"   : forecast_7,   # ✅ new
        })
    except Exception as e:
        print(f"WEATHER ERROR: {e}")
        return jsonify({"error": str(e)}), 500

# ✅ This should already be at the bottom — don't touch it
if __name__ == "__main__":
    app.run(debug=True)
