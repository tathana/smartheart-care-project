import sqlite3

def check_users():
    conn = sqlite3.connect("dev.db")
    cursor = conn.cursor()
    try:
        # Get column names
        cursor.execute("PRAGMA table_info(users);")
        cols = cursor.fetchall()
        col_names = [col[1] for col in cols]
        print(f"Columns in users: {col_names}")
        
        # Select all columns safely
        query_cols = ", ".join(col_names)
        cursor.execute(f"SELECT {query_cols} FROM users;")
        rows = cursor.fetchall()
        print("--- Registered Users in Database ---")
        for row in rows:
            user_data = dict(zip(col_names, row))
            print(f"Name: {user_data.get('full_name')} | Email: {user_data.get('email')} | Role: {user_data.get('role_id')}")
    except Exception as e:
        print(f"Error querying users: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    check_users()
