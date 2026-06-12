from flask import Flask, request, jsonify
from flask_cors import CORS
import faiss
import json
import pickle
import numpy as np
import os
from dotenv import load_dotenv
from google import genai

# Load env
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)

# ✅ FIX: Enable CORS properly
CORS(app, resources={r"/*": {"origins": "*"}})

# Load files
index = faiss.read_index("kb_index.faiss")

with open("kb_texts.json", "r") as f:
    texts = json.load(f)

with open("tfidf_vectorizer.pkl", "rb") as f:
    vectorizer = pickle.load(f)

# Retrieve function
def retrieve_context(query, k=3):
    query_vec = vectorizer.transform([query]).toarray().astype("float32")
    _, indices = index.search(query_vec, k)
    return "\n".join([texts[i] for i in indices[0]])

# ✅ FIX: Add OPTIONS method
@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return jsonify({}), 200

    data = request.json
    user_query = data.get("message")

    print("User:", user_query)  # debug

    context = retrieve_context(user_query)

    prompt = f"""
You are a helpful support assistant.
First, try to answer using the context below.
If the context does not contain relevant information, answer the question using your general knowledge.

Context:
{context}

Question:
{user_query}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    print("Bot:", response.text)  # debug

    return jsonify({"answer": response.text})

# Home route
@app.route("/")
def home():
    return "Backend is running ✅"

if __name__ == "__main__":
    app.run(debug=True)