import tensorflow as tf

# Load old model (.h5)
model = tf.keras.models.load_model("rice_leaf_disease_model.h5")

print("✅ H5 model loaded")

# Save in new Keras format
model.save("rice_model.keras")

print("✅ Model converted to .keras successfully")