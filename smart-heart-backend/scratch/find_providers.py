import os

def find_ecg_provider():
    path = "d:/Capstone Project/SmartHeart-Care-App/lib"
    for root, dirs, files in os.walk(path):
        for file in files:
            if "provider" in file.lower() and file.endswith(".dart"):
                print(f"Found provider: {os.path.relpath(os.path.join(root, file), path)}")

if __name__ == "__main__":
    find_ecg_provider()
