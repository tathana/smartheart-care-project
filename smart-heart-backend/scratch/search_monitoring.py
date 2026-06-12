def search_imports():
    path = "d:/Capstone Project/SmartHeart-Care-App/lib/screens/monitoring_screen.dart"
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        print("--- Imports in monitoring_screen.dart ---")
        for i, line in enumerate(lines):
            line_num = i + 1
            if line.strip().startswith("import "):
                print(f"L{line_num}: {line.strip()}")
    except Exception as e:
        print(f"Error reading file: {e}")

if __name__ == "__main__":
    search_imports()
