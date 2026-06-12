def search_upload():
    path = "d:/Capstone Project/SmartHeart-Care-App/lib/features/ecg/presentation/screens/upload_screen.dart"
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        print("--- Occurrences in upload_screen.dart ---")
        for i, line in enumerate(lines):
            if "ApiService" in line or "CloudApi" in line or "Sync" in line or "Auth" in line or "showSnackBar" in line or "credentials" in line:
                print(f"L{i+1}: {line.strip()}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    search_upload()
