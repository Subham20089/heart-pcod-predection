from flask import Blueprint, request, jsonify, render_template
from groq import Groq
from dotenv import load_dotenv
import os

chatboat_blueprint = Blueprint(
    "chatbot_app",
    __name__,
    template_folder="templates",
    static_folder="static"
)

load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

if not API_KEY:
    raise Exception("❌ API Key not found! Add GROQ_API_KEY to your .env file")

client = Groq(api_key=API_KEY)

SYSTEM_PROMPT = """
You are a multilingual medical assistant.

===========================
ENGLISH:
- Clear explanation
- 4–6 precautions
- When to visit doctor
===========================
HINDI:
- Same meaning
===========================
ODIA:
- Short, clear lines
===========================
Rules:
- No medicines
- Only safe advice
"""

@chatboat_blueprint.route("/")
def home():
    return render_template("chatboat.html")

@chatboat_blueprint.route("/ask", methods=["POST"])
def ask():
    user_msg = request.json.get("message", "")

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg}
            ]
        )

        reply = response.choices[0].message.content
        return jsonify({"reply": reply})

    except Exception as e:
        return jsonify({"reply": f"⚠ Server Error: {str(e)}"})
