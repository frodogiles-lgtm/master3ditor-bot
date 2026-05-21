import os
import re
import json
from flask import Flask, request
import requests
import openai

app = Flask(__name__)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

openai.api_key = OPENAI_API_KEY

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

# -----------------------------
# TEXT CLEANING ENGINE
# -----------------------------
def clean_text(text):
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^\x00-\x7F]+", "", text)
    return text

# -----------------------------
# OPENAI REWRITE ENGINE
# -----------------------------
def rewrite_text(text, style):
    prompt = f"Rewrite the following text in a {style} tone:\n\n{text}"
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300
    )
    return response.choices[0].message["content"]

# -----------------------------
# OPENAI GENERATION ENGINE
# -----------------------------
def generate_content(task, details):
    prompt = f"Generate {task} based on the following details:\n\n{details}"
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=400
    )
    return response.choices[0].message["content"]

# -----------------------------
# TELEGRAM MESSAGE HANDLER
# -----------------------------
def send_message(chat_id, text):
    payload = {"chat_id": chat_id, "text": text}
    requests.post(TELEGRAM_API, json=payload)

@app.route("/", methods=["POST"])
def webhook():
    data = request.get_json()

    if "message" not in data:
        return "ok"

    chat_id = data["message"]["chat"]["id"]
    text = data["message"].get("text", "")

    # Commands
    if text.startswith("/start"):
        send_message(chat_id,
            "Welcome to Editor95 Bot!\n\n"
            "Commands:\n"
            "/clean - Clean messy text\n"
            "/rewrite - Rewrite text in a chosen style\n"
            "/generate - Generate content\n"
        )
        return "ok"

    if text.startswith("/clean"):
        send_message(chat_id, "Send me the text you want cleaned.")
        return "ok"

    if text.startswith("/rewrite"):
        send_message(chat_id,
            "Send text in this format:\n\n"
            "style: professional\n"
            "text: your text here"
        )
        return "ok"

    if text.startswith("/generate"):
        send_message(chat_id,
            "Send content in this format:\n\n"
            "task: product description\n"
            "details: your details here"
        )
        return "ok"

    # CLEAN MODE
    if "clean" in text.lower():
        cleaned = clean_text(text.replace("/clean", ""))
        send_message(chat_id, cleaned)
        return "ok"

    # REWRITE MODE
    if "style:" in text and "text:" in text:
        try:
            style = text.split("style:")[1].split("text:")[0].strip()
            body = text.split("text:")[1].strip()
            rewritten = rewrite_text(body, style)
            send_message(chat_id, rewritten)
        except:
            send_message(chat_id, "Format error. Try again.")
        return "ok"

    # GENERATE MODE
    if "task:" in text and "details:" in text:
        try:
            task = text.split("task:")[1].split("details:")[0].strip()
            details = text.split("details:")[1].strip()
            output = generate_content(task, details)
            send_message(chat_id, output)
        except:
            send_message(chat_id, "Format error. Try again.")
        return "ok"

    # DEFAULT
    send_message(chat_id, "I didn't understand that. Use /start.")
    return "ok"

@app.route("/", methods=["GET"])
def index():
    return "Bot running."

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)