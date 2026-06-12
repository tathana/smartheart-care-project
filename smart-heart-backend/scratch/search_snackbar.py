import os

def search_snackbars():
    path = "d:/Capstone Project/SmartHeart-Care-App/lib/screens/monitoring_screen.dart"
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        print("--- SnackBars in monitoring_screen.dart ---")
        for i, line in enumerate(lines):
            if "showSnackBar" in line or "SnackBar" in line:
                print(f"L{i+1}: {line.strip()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    search_snackbars()
