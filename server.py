from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
import os
from google import genai
from dotenv import load_dotenv

import json

from database import (
    initialize_database,
    create_user,
    get_user_by_username,
    get_user_by_id,
    verify_password,
    update_password,
    get_user_conversations,
    create_conversation,
    update_conversation,
    delete_conversation,
    delete_all_conversations
)
app = Flask(__name__)

# Load environment variables
load_dotenv()

app.secret_key = os.environ.get("FLASK_SECRET_KEY")

# Initialize database tables
initialize_database()


# ========================================
# GEMINI AI API CONFIGURATION
# ========================================

API_KEY = os.environ.get("GEMINI_API_KEY")

print("GEMINI KEY FOUND:", bool(API_KEY))

client = genai.Client(api_key=API_KEY) if API_KEY else None

print("GEMINI CLIENT READY:", client is not None)


# ========================================
# HOME PAGE
# ========================================
# Home Page
@app.route("/")
def home():

    # Check whether user is logged in
    if "user_id" not in session:

        if session.get("visited_before"):
            return redirect(url_for("login"))

        return redirect(url_for("signup"))

    # Get logged-in user details
    user = get_user_by_id(session["user_id"])

    # If user does not exist
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    # Open chatbot page with user details
    return render_template("index.html", user=user)

# Settings Page
@app.route("/settings")
def settings():

    # Check whether user is logged in
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Get logged-in user details
    user = get_user_by_id(session["user_id"])

    if user is None:
        session.clear()
        return redirect(url_for("login"))

    return render_template("settings.html", user=user)
# Change Password
@app.route("/change-password", methods=["POST"])
def change_password():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    # Get form data
    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    # Get logged-in user
    user = get_user_by_id(session["user_id"])

    if user is None:
        session.clear()
        return redirect(url_for("login"))

    # Check current password
    if not verify_password(user, current_password):
        flash("Current password is incorrect.", "error")
        return redirect(url_for("settings"))

    # Check new password length
    if len(new_password) < 8:
        flash("New password must be at least 8 characters.", "error")
        return redirect(url_for("settings"))

    # Check password confirmation
    if new_password != confirm_password:
        flash("New passwords do not match.", "error")
        return redirect(url_for("settings"))

    # Prevent using the same password
    if current_password == new_password:
        flash("New password must be different from current password.", "error")
        return redirect(url_for("settings"))

    # Update password in database
    update_password(session["user_id"], new_password)

    flash("Password changed successfully!", "success")
    return redirect(url_for("settings"))

# ========================================
# USER SIGNUP ROUTE
# ========================================


@app.route("/signup", methods=["GET", "POST"])
def signup():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, username, email, password, confirm_password]):

            flash("Please fill in all fields.", "error")
            return redirect(url_for("signup"))

        if len(username) < 3:

            flash("Username must contain at least 3 characters.", "error")
            return redirect(url_for("signup"))

        if len(password) < 8:

            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("signup"))

        if password != confirm_password:

            flash("Passwords do not match.", "error")
            return redirect(url_for("signup"))

        success, message = create_user(
            full_name,
            username,
            email,
            password
        )

        if success:

            user = get_user_by_username(username)

            session["user_id"] = user["id"]

            flash("Account created successfully!", "success")

            return redirect(url_for("home"))

        else:

            flash(message, "error")

            return redirect(url_for("signup"))

    return render_template("signup.html")

# ========================================
# USER LOGIN ROUTE
# ========================================

@app.route("/login", methods=["GET", "POST"])
def login():


    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()

        password = request.form.get("password", "")

        # Check empty fields
        if not username or not password:

            flash("Please enter username and password.", "error")

            return redirect(url_for("login"))

        # Find user in database
        user = get_user_by_username(username)

        # Verify password
        if user and verify_password(user, password):

            session["user_id"] = user["id"]

            flash("Login successful!", "success")

            return redirect(url_for("home"))

        else:

            flash("Invalid username or password.", "error")

            return redirect(url_for("login"))

    return render_template("login.html")
# ========================================
# USER LOGOUT ROUTE
# ========================================

@app.route("/logout")
def logout():

    # Remove login information
    session.pop("user_id", None)

    # Remember that this visitor has already visited
    session["visited_before"] = True

    flash("You have been logged out successfully.", "success")

    return redirect(url_for("login"))


# ========================================
# CHAT HISTORY API ROUTES
# ========================================

# 1. LOAD USER CHAT HISTORY
@app.route("/conversations", methods=["GET"])
def load_user_chats():

    if "user_id" not in session:
        return jsonify({"error": "Please login first."}), 401

    user_id = session["user_id"]

    chats = get_user_conversations(user_id)

    for chat in chats:
        try:
            chat["messages"] = json.loads(chat["messages"])
        except (TypeError, json.JSONDecodeError):
            chat["messages"] = []

    return jsonify({"conversations": chats})

# Clear All Chat History
@app.route("/conversations/clear", methods=["POST"])
def clear_all_chats():

    # Check login
    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    # Delete only logged-in user's conversations
    delete_all_conversations(session["user_id"])

    return jsonify({
        "success": True,
        "message": "All chat history deleted successfully!"
    }), 200


# 2. CREATE NEW CHAT
@app.route("/conversations", methods=["POST"])
def save_new_chat():

    if "user_id" not in session:
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json() or {}

    title = data.get("title", "New Chat")
    messages = data.get("messages", [])

    if not isinstance(title, str) or not isinstance(messages, list):
        return jsonify({"error": "Invalid chat data."}), 400

    user_id = session["user_id"]

    chat_id = create_conversation(
        user_id,
        title,
        json.dumps(messages)
    )

    return jsonify({
        "success": True,
        "id": chat_id
    }), 201


# 3. UPDATE EXISTING CHAT
@app.route("/conversations/<int:conversation_id>", methods=["PUT"])
def save_existing_chat(conversation_id):

    if "user_id" not in session:
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json() or {}

    title = data.get("title")
    messages = data.get("messages")

    if not isinstance(title, str) or not isinstance(messages, list):
        return jsonify({"error": "Invalid chat data."}), 400

    user_id = session["user_id"]

    success = update_conversation(
        user_id,
        conversation_id,
        title,
        json.dumps(messages)
    )

    if not success:
        return jsonify({"error": "Conversation not found."}), 404

    return jsonify({"success": True})


# 4. DELETE CHAT
@app.route("/conversations/<int:conversation_id>", methods=["DELETE"])
def remove_user_chat(conversation_id):

    if "user_id" not in session:
        return jsonify({"error": "Please login first."}), 401

    user_id = session["user_id"]

    success = delete_conversation(user_id, conversation_id)

    if not success:
        return jsonify({"error": "Conversation not found."}), 404

    return jsonify({"success": True})


# ========================================
# CHATBOT RESPONSE FUNCTION
# ========================================

def rule_based_response(message):

    message = message.strip().lower().rstrip("?.!")

    if message == "bye":
        return "Bye! Have a good day!"

    elif message == "help":
        return """I can help you with:
        1. Artificial Intelligence
        2. Machine Learning
        3. Deep Learning
        4. Python Programming
        5. Data Science
        6. Chatbot Development

        Ask me anything about these topics!"""

    elif message in ["hello", "hi", "hey"]:
        return "Hello! How can I help you?"

    elif message == "how are you":
        return "I'm good, thank you! How about you?"

    elif message == "what is ai":
        return "AI is artificial intelligence that can perform tasks that typically require human intelligence, such as learning, reasoning, problem-solving, and understanding natural language."

    elif message == "what is machine learning":
        return "Machine learning is a subset of AI that involves training algorithms to learn patterns from data and make predictions or decisions without being explicitly programmed."

    elif message == "what is deep learning":
        return "Deep learning is a subset of machine learning that uses artificial neural networks to model and solve complex problems."

    elif message in ["what is python", "what is a python"]:
        return "Python is a high-level, interpreted programming language known for its simplicity and readability."

    elif message == "what is chatbot":
        return "A chatbot is a computer program designed to simulate conversation with human users."

    elif message == "what is healthcare":
        return "Healthcare refers to the maintenance or improvement of health through the prevention, diagnosis, treatment, and management of diseases."

    elif message == "what is data science":
        return "Data science uses scientific methods, processes, algorithms, and systems to extract knowledge and insights from data."

    else:
        return "Sorry, I don't understand your question."
    # Gemini AI Response

# Gemini AI Response

def chatbot_response(message):

    print("GEMINI FUNCTION CALLED:", message)

    if client is None:
        return "Gemini API key is not loaded."

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=(
                "You are a helpful AI assistant. "
                "Answer naturally and clearly. "
                "Reply in Hindi if the user writes in Hindi, "
                "otherwise reply in English.\n\n"
                + message
            )
        )

        if response.text:
            print("GEMINI RESPONSE:", response.text)
            return response.text.strip()

        return "Gemini returned an empty response."

    except Exception as error:
        print("GEMINI ERROR:", repr(error))
        return "Gemini API Error: " + str(error)


@app.route("/chat", methods=["POST"])
def chat():

    # Check user login
    if "user_id" not in session:

        return jsonify({"reply": "Please login first."}), 401

    data = request.get_json() or {}

    user_message = data.get("message", "")

    print("CHAT ROUTE HIT:", user_message)

    reply = chatbot_response(user_message)

    return jsonify({"reply": reply})


if __name__ == "__main__":
    app.run(debug=True)
