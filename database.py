import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

# Database file location
DATABASE = Path(__file__).resolve().parent / "chatbot.db"


# Connect to database
def get_connection():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# Create database tables
def initialize_database():

    connection = get_connection()

    cursor = connection.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            full_name TEXT NOT NULL,

            username TEXT NOT NULL COLLATE NOCASE UNIQUE,

            email TEXT NOT NULL COLLATE NOCASE UNIQUE,

            password_hash TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    # Chat history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            title TEXT NOT NULL,

            messages TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
            REFERENCES users(id)
            ON DELETE CASCADE

        )
    """)

    connection.commit()

    connection.close()


# Register a new user
def create_user(full_name, username, email, password):

    connection = get_connection()

    try:

        password_hash = generate_password_hash(password)

        connection.execute("""
            INSERT INTO users
            (full_name, username, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, (full_name, username, email, password_hash))

        connection.commit()

        return True, "Account created successfully!"

    except sqlite3.IntegrityError:

        return False, "Username or email already exists."

    finally:

        connection.close()


# Find user by username
def get_user_by_username(username):

    connection = get_connection()

    user = connection.execute("""
        SELECT * FROM users
        WHERE username = ?
    """, (username,)).fetchone()

    connection.close()

    return user

# Find user by ID
def get_user_by_id(user_id):

    connection = get_connection()

    try:
        user = connection.execute("""
            SELECT id, full_name, username, email
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        return user

    finally:
        connection.close()



# Verify login password
def verify_password(user, password):
    

    if user is None:
        return False

    return check_password_hash(
        user["password_hash"],
        password
    )
# Update User Password
def update_password(user_id, new_password):

    connection = get_connection()

    try:
        password_hash = generate_password_hash(new_password)

        connection.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (password_hash, user_id))

        connection.commit()

        return True

    finally:
        connection.close()


# ========================================
# CHAT HISTORY FUNCTIONS
# ========================================

# 1. Get all conversations of a user
def get_user_conversations(user_id):

    connection = get_connection()

    try:

        conversations = connection.execute("""
            SELECT id, title, messages, created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,)).fetchall()

        return [dict(chat) for chat in conversations]

    finally:
        connection.close()


# 2. Create a new conversation
def create_conversation(user_id, title, messages):

    connection = get_connection()

    try:

        cursor = connection.execute("""
            INSERT INTO conversations
            (user_id, title, messages)
            VALUES (?, ?, ?)
        """, (user_id, title, messages))

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


# 3. Update an existing conversation
def update_conversation(user_id, conversation_id, title, messages):

    connection = get_connection()

    try:

        cursor = connection.execute("""
            UPDATE conversations
            SET title = ?, messages = ?
            WHERE id = ? AND user_id = ?
        """, (title, messages, conversation_id, user_id))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


# 4. Delete a conversation
def delete_conversation(user_id, conversation_id):

    connection = get_connection()

    try:

        cursor = connection.execute("""
            DELETE FROM conversations
            WHERE id = ? AND user_id = ?
        """, (conversation_id, user_id))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()
        # Delete All Conversations of a User
def delete_all_conversations(user_id):

    connection = get_connection()

    try:
        connection.execute("""
            DELETE FROM conversations
            WHERE user_id = ?
        """, (user_id,))

        connection.commit()

        return True

    finally:
        connection.close()


# Run database setup
if __name__ == "__main__":

    initialize_database()

    print("Database created successfully!")
