import os
import threading
from flask import Flask, request, jsonify
from groq import Groq

app = Flask(__name__)

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY missing")

client = Groq(api_key=api_key)

sessions = {}
lock = threading.Lock()

SYSTEM_PROMPT = (
    "You are JARVIS, a helpful AI assistant. "
    "Call the user Boss. "
    "Reply in the language the user uses."
)

@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "JARVIS server is online"})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "JARVIS backend online"})

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}

    message = data.get("message", "").strip()
    session_id = data.get("session_id", "").strip()

    if not message:
        return jsonify({"error": "Empty message"}), 400

    if not session_id or len(session_id) > 100:
        return jsonify({"error": "Valid session_id required"}), 400

    if len(message) > 4000:
        return jsonify({"error": "Message too long"}), 400

    with lock:
        history = sessions.setdefault(
            session_id,
            [{"role": "system", "content": SYSTEM_PROMPT}]
        )

        history.append({"role": "user", "content": message})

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
            return jsonify({"error": "AI connection failed"}), 502

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8765))
    app.run(host="0.0.0.0", port=port)
