import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
from tensorflow.keras.preprocessing import image

# Load trained model
model = tf.keras.models.load_model("rice_model.keras")
print("✅ Model loaded successfully")

# Classes
class_names = [
    "Bacterial Leaf Blight",
    "Brown Spot",
    "Healthy Rice Leaf",
    "Leaf Blast",
    "Leaf scald",
    "Narrow Brown Leaf Spot",
    "Rice Hispa",
    "Sheath Blight"
]

# Load and preprocess image
img_path = "bacteria.png"
img = image.load_img(img_path, target_size=(224, 224))
img_array = image.img_to_array(img) / 255.0
img_array = np.expand_dims(img_array, axis=0)

# Predict
predictions = model.predict(img_array)
predicted_class = class_names[np.argmax(predictions)]
confidence = np.max(predictions)

# Terminal output
print("\n🌿 Prediction Result")
print("Disease    :", predicted_class)
print("Confidence :", round(confidence * 100, 2), "%")

# Visual output
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

ax1.imshow(image.load_img(img_path, target_size=(224, 224)))
ax1.axis("off")
ax1.set_title(f"Disease: {predicted_class}\nConfidence: {round(confidence * 100, 2)}%",
              fontsize=13, fontweight="bold", color="green")

ax2.barh(class_names, predictions[0] * 100, color="#90CAF9")
ax2.set_xlabel("Confidence (%)")
ax2.set_title("All Class Probabilities")
ax2.set_xlim(0, 100)

plt.tight_layout()
plt.savefig("prediction_result.png")
plt.show()