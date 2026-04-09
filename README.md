# 🌾 AgriDetect AI – Smart Crop Disease Detection & Farming Assistant

## 📌 Project Overview

**AgriDetect AI** is an AI-powered web application designed to help farmers detect crop diseases and receive smart farming guidance.
The system analyzes crop images using a deep learning model and provides disease predictions along with weather-based agricultural recommendations.

This project was developed as a **collaborative group project** to combine Artificial Intelligence, Web Development, and API integration for real-world agricultural support.

---

## 🚀 Features

* 🌱 Crop disease detection using Deep Learning (MobileNetV3)
* 📷 Image upload and prediction system
* 🌦 Weather-based farming suggestions
* 🤖 AI assistant powered by Groq API
* 💻 Interactive web interface using Flask
* 📊 Real-time prediction results

---

## 🛠️ Tech Stack

**Frontend**

* HTML
* CSS
* JavaScript

**Backend**

* Python
* Flask

**AI / ML**

* TensorFlow / Keras
* MobileNetV3 Model

**APIs**

* Groq API (AI Assistant)
* Weather API

---

## 📂 Project Structure

```
agriDetect/
│
├── app.py                 # Main Flask application
├── templates/             # HTML pages
├── static/                # CSS, JS, images
├── models/                # Trained AI model (not included)
├── Data/                  # Dataset (not included)
├── .env                   # API keys (ignored for security)
└── requirements.txt
```

---

## ⚙️ Installation & Setup

### 1️⃣ Clone Repository

```
git clone https://github.com/saranya261/agriDetect.git
cd agriDetect
```

### 2️⃣ Create Virtual Environment

```
python -m venv venv
venv\Scripts\activate
```

### 3️⃣ Install Dependencies

```
pip install -r requirements.txt
```

### 4️⃣ Create `.env` File

Create a `.env` file and add:

```
GROQ_API=your_api_key
WEATHER_API=your_api_key
```

### 5️⃣ Run Application

```
python app.py
```

Open:

```
http://127.0.0.1:5000
```

---

## 👩‍💻 Team Members

* Deepika – Frontend Development
* Meghana – Backend and API Integration
* Saranya & Asritha– ML Part
* Manya – Testing & Documentation



---

## 🔒 Note

Datasets and trained models are not included due to large file size.

---

## 🌍 Future Improvements

* Mobile application support
* Multi-crop disease detection
* Farmer language translation support
* Live satellite/weather integration

---

