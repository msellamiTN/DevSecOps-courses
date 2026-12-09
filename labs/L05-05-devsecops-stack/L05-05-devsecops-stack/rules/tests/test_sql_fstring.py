import sqlite3

cursor = sqlite3.connect(":memory:").cursor()
user_id = "42"

# ruleid: d2-sql-fstring
cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")

# ok: d2-sql-fstring
cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
