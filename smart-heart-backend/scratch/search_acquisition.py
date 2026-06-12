import os

def search_text(query):
    path = "d:/Capstone Project/SmartHeart-Care-App/lib"
    print(f"--- Searching for '{query}' ---")
    for root, dirs, files in os.walk(path):
        for file in files:
            if file.endswith(".dart"):
                full_path = os.path.join(root, file)
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    if query.lower() in content.lower():
                        lines = content.splitlines()
                        for idx, line in enumerate(lines):
                            if query.lower() in line.lower():
                                relative = os.path.relpath(full_path, path)
                                print(f"{relative}:{idx+1}: {line.strip()}")
                except Exception:
                    pass

if __name__ == "__main__":
    search_text("Clinical ECG Acquisition")
