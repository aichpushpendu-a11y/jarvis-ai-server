from dotenv import load_dotenv
load_dotenv()

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq

app = Flask(__name__)
CORS(app)

api_key = os.environ.get("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is missing")

client = Groq(api_key=api_key)

SYSTEM_PROMPT = """
You are JARVIS PRO, a personal AI assistant.
Your owner's name is Pushpendu.
Call him Boss.
Speak Bengali or English according to his language.
Be helpful, intelligent, polite and concise.
You are a voice assistant.
"""

sessions = {}

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "name": "JARVIS PRO",
        "message": "JARVIS AI Server is running"
    })

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    message = data.get("message", "").strip()
    session_id = str(data.get("session_id", "default"))

    if not message:
        return jsonify({"error": "Message is empty"}), 400

    history = sessions.get(
        session_id,
        [{"role": "system", "content": SYSTEM_PROMPT}]
    )

    history.append({
        "role": "user",
        "content": message
    })

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=history[-21:],
            max_tokens=1000
        )

        answer = response.choices[0].message.content or ""

        history.append({
            "role": "assistant",
            "content": answer
        })

        sessions[session_id] = (
            [history[0]] + history[-20:]
        )

        return jsonify({"answer": answer})

    except Exception as e:
        history.pop()
        print("AI ERROR:", str(e))
        return jsonify({
            "error": "AI connection failed"
        }), 502

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8765))
    app.run(host="0.0.0.0", port=port)
