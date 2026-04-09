# ============================================================
#   Rice Leaf Disease Detection — Transfer Learning Pipeline
#   Model: MobileNetV3Large (pretrained on ImageNet)
#   Framework: TensorFlow / Keras
# ============================================================

# ── 1. Imports ───────────────────────────────────────────────
import os
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV3Large
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau

from sklearn.metrics import classification_report, confusion_matrix

print("TensorFlow version:", tf.__version__)

# ── 2. Configuration ─────────────────────────────────────────
IMG_SIZE    = (224, 224)
BATCH_SIZE  = 32
EPOCHS      = 30
FT_EPOCHS   = 10
DROPOUT     = 0.4
DENSE_UNITS = 256

# Paths
BASE_DIR  = os.path.join("Data", "Rice leaf disease")
TRAIN_DIR = os.path.join(BASE_DIR, "Training data")
VAL_DIR   = os.path.join(BASE_DIR, "Validation data")
TEST_DIR  = os.path.join(BASE_DIR, "Testing data")

MODEL_SAVE_PATH = "rice_model_v3.keras"

# ── Path Validation ──────────────────────────────────────────
for path, name in [(TRAIN_DIR, "Train"), (VAL_DIR, "Val"), (TEST_DIR, "Test")]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"❌ {name} folder not found: {path}\n"
                                 f"   Please update the path in Section 2 above.")
    else:
        print(f"✅ {name} folder found: {path}")

# ── 3. Data Generators ───────────────────────────────────────
# MobileNetV3 expects pixels scaled to [-1, 1] via preprocess_input
preprocess = tf.keras.applications.mobilenet_v3.preprocess_input

train_datagen = ImageDataGenerator(
    preprocessing_function=preprocess,
    rotation_range=20,
    width_shift_range=0.15,
    height_shift_range=0.15,
    shear_range=0.1,
    zoom_range=0.2,
    horizontal_flip=True,
    fill_mode="nearest",
)

val_datagen  = ImageDataGenerator(preprocessing_function=preprocess)
test_datagen = ImageDataGenerator(preprocessing_function=preprocess)

# ── Load images from directories ────────────────────────────
train_gen = train_datagen.flow_from_directory(
    TRAIN_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    shuffle=True,
)

val_gen = val_datagen.flow_from_directory(
    VAL_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    shuffle=False,
)

test_gen = test_datagen.flow_from_directory(
    TEST_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="categorical",
    shuffle=False,
)

# Derive class names and count
CLASS_NAMES = list(train_gen.class_indices.keys())
NUM_CLASSES = len(CLASS_NAMES)
print(f"\nClasses found ({NUM_CLASSES}): {CLASS_NAMES}")

# ── 4. Build the Model ───────────────────────────────────────
base_model = MobileNetV3Large(
    input_shape=IMG_SIZE + (3,),
    include_top=False,
    weights="imagenet",
    minimalistic=False,
)

base_model.trainable = False
print(f"\nBase model layers: {len(base_model.layers)}  |  All frozen ✓")

inputs  = tf.keras.Input(shape=IMG_SIZE + (3,))
x       = base_model(inputs)
x       = layers.GlobalAveragePooling2D()(x)
x       = layers.BatchNormalization()(x)
x       = layers.Dense(DENSE_UNITS, activation="relu")(x)
x       = layers.Dropout(DROPOUT)(x)
outputs = layers.Dense(NUM_CLASSES, activation="softmax")(x)

model = models.Model(inputs, outputs, name="RiceLeafDisease_MobileNetV3Large")
model.summary()

# ── 5. Compile ───────────────────────────────────────────────
model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
    loss="categorical_crossentropy",
    metrics=["accuracy"],
)

# ── 6. Callbacks ─────────────────────────────────────────────
early_stop = EarlyStopping(
    monitor="val_accuracy",
    patience=6,
    restore_best_weights=True,
    verbose=1,
)

reduce_lr = ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=3,
    min_lr=1e-7,
    verbose=1,
)

# ── 7. Phase 1 — Train classifier head (base frozen) ─────────
print("\n" + "=" * 55)
print("  Phase 1 — Training classifier head (base frozen)")
print("=" * 55)

history = model.fit(
    train_gen,
    epochs=EPOCHS,
    validation_data=val_gen,
    callbacks=[early_stop, reduce_lr],
)

# ── 8. Phase 2 — Fine-tuning (unfreeze last 30 layers) ───────
UNFREEZE_FROM = -30

base_model.trainable = True
for layer in base_model.layers[:UNFREEZE_FROM]:
    layer.trainable = False

trainable_count = sum(1 for l in base_model.layers if l.trainable)
print(f"\nFine-tuning: {trainable_count} base layers unfrozen")

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
    loss="categorical_crossentropy",
    metrics=["accuracy"],
)

print("\n" + "=" * 55)
print("  Phase 2 — Fine-tuning (partial base unfrozen)")
print("=" * 55)

ft_early_stop = EarlyStopping(
    monitor="val_accuracy",
    patience=5,
    restore_best_weights=True,
    verbose=1,
)

ft_reduce_lr = ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=3,
    min_lr=1e-8,
    verbose=1,
)

history_ft = model.fit(
    train_gen,
    epochs=FT_EPOCHS,
    validation_data=val_gen,
    callbacks=[ft_early_stop, ft_reduce_lr],
)

# ── 9. Evaluate on Test Set ──────────────────────────────────
print("\n" + "=" * 55)
print("  Evaluating on Test Dataset")
print("=" * 55)

test_loss, test_acc = model.evaluate(test_gen, verbose=1)
print(f"\nTest Accuracy : {test_acc * 100:.2f}%")
print(f"Test Loss     : {test_loss:.4f}")

# ── 10. Confusion Matrix & Classification Report ─────────────
test_gen.reset()
y_pred_probs = model.predict(test_gen, verbose=1)
y_pred = np.argmax(y_pred_probs, axis=1)
y_true = test_gen.classes

print("\nClassification Report:")
print(classification_report(y_true, y_pred, target_names=CLASS_NAMES))

cm = confusion_matrix(y_true, y_pred)

plt.figure(figsize=(max(8, NUM_CLASSES), max(6, NUM_CLASSES)))
sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="YlOrRd",
    xticklabels=CLASS_NAMES,
    yticklabels=CLASS_NAMES,
)
plt.title("Confusion Matrix — Rice Leaf Disease Detection", fontsize=14, pad=15)
plt.xlabel("Predicted Label", fontsize=12)
plt.ylabel("True Label", fontsize=12)
plt.xticks(rotation=45, ha="right")
plt.yticks(rotation=0)
plt.tight_layout()
plt.savefig("confusion_matrix.png", dpi=150)
plt.show()
print("Confusion matrix saved → confusion_matrix.png")

# ── 11. Training History Plot ─────────────────────────────────
def combine_histories(h1, h2, metric):
    return h1.history[metric] + h2.history[metric]

acc      = combine_histories(history, history_ft, "accuracy")
val_acc  = combine_histories(history, history_ft, "val_accuracy")
loss     = combine_histories(history, history_ft, "loss")
val_loss = combine_histories(history, history_ft, "val_loss")

epochs_range = range(1, len(acc) + 1)
phase1_end   = len(history.history["accuracy"])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle("Rice Leaf Disease — Training History", fontsize=15, fontweight="bold")

ax1.plot(epochs_range, acc,     label="Train Accuracy",      color="#2196F3", linewidth=2)
ax1.plot(epochs_range, val_acc, label="Validation Accuracy", color="#4CAF50", linewidth=2)
ax1.axvline(phase1_end, color="orange", linestyle="--", linewidth=1.5, label="Fine-tuning start")
ax1.set_title("Accuracy")
ax1.set_xlabel("Epoch")
ax1.set_ylabel("Accuracy")
ax1.legend()
ax1.grid(alpha=0.3)

ax2.plot(epochs_range, loss,     label="Train Loss",      color="#F44336", linewidth=2)
ax2.plot(epochs_range, val_loss, label="Validation Loss", color="#FF9800", linewidth=2)
ax2.axvline(phase1_end, color="orange", linestyle="--", linewidth=1.5, label="Fine-tuning start")
ax2.set_title("Loss")
ax2.set_xlabel("Epoch")
ax2.set_ylabel("Loss")
ax2.legend()
ax2.grid(alpha=0.3)

plt.tight_layout()
plt.savefig("training_history.png", dpi=150)
plt.show()
print("Training history plot saved → training_history.png")

# ── 12. Save the Model ───────────────────────────────────────
model.save(MODEL_SAVE_PATH)
print(f"\nModel saved → {MODEL_SAVE_PATH}")

# ── 13. Quick Single-Image Inference ─────────────────────────
def predict_image(img_path, model, class_names):
    from tensorflow.keras.preprocessing import image as keras_image

    img       = keras_image.load_img(img_path, target_size=IMG_SIZE)
    img_array = keras_image.img_to_array(img)
    img_array = tf.keras.applications.mobilenet_v3.preprocess_input(img_array)
    img_array = np.expand_dims(img_array, axis=0)

    preds = model.predict(img_array, verbose=0)
    idx   = np.argmax(preds[0])
    return class_names[idx], preds[0][idx] * 100

# pred_class, confidence = predict_image("sample_leaf.jpg", model, CLASS_NAMES)
# print(f"Prediction: {pred_class}  |  Confidence: {confidence:.1f}%")

print("\n✅  Pipeline complete!")