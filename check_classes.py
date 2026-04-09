from tensorflow.keras.preprocessing.image import ImageDataGenerator

datagen = ImageDataGenerator(rescale=1./255)

train_generator = datagen.flow_from_directory(
    "Data/Rice leaf disease/Training data",
    target_size=(224,224),
    batch_size=32,
    class_mode='categorical'
)

print(train_generator.class_indices)