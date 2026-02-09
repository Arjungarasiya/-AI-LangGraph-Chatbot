# auth.py
import sqlite3
import uuid
import hashlib

DB_PATH = "chatbot.db"





# ==========================================
# helpers
# ========================================== 

def get_db():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()




# ==========================================
#  SIGNUP 
# ========================================== 


def signup_user(email: str, password: str):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT 1 FROM users WHERE email = ?",
        (email,)
    )
    if cursor.fetchone():
        return False, "Email already registered"

    user_id = str(uuid.uuid4())
    password_hash = hash_password(password)

    cursor.execute(
        """
        INSERT INTO users (user_id, email, password_hash, is_verified)
        VALUES (?, ?, ?, 1)
        """,
        (user_id, email, password_hash)
    )
    conn.commit()
    conn.close()

    return True, "Signup successful"





# ==========================================
#  LOGIN
# ==========================================
def login_user(email: str, password: str):
    conn = get_db()
    cursor = conn.cursor()

    password_hash = hash_password(password)

    cursor.execute(
        """
        SELECT user_id FROM users
        WHERE email = ? AND password_hash = ?
        """,
        (email, password_hash)
    )

    row = cursor.fetchone()
    conn.close()

    if not row:
        return False, "Invalid email or password"

    return True, row[0]
