from ultralytics import YOLO
import os

print("Testing YOLO import...")
print(f"Current directory: {os.getcwd()}")

# Check if weights directory exists
weights_path = os.path.join(os.path.dirname(__file__), 'weights', 'best.pt')
print(f"Weights path: {weights_path}")
print(f"Weights file exists: {os.path.exists(weights_path)}")

try:
    # Try to load the model
    model = YOLO(weights_path)
    print("Model loaded successfully!")
    print(f"Model names: {model.names}")
except Exception as e:
    print(f"Error loading model: {e}")
