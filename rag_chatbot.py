import faiss
import json
import pickle
import numpy as np
import os
from dotenv import load_dotenv
from google import genai

# Load env variables
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Load FAISS index
index = faiss.read_index("kb_index.faiss")

# Load texts
with open("kb_texts.json", "r") as f:
    texts = json.load(f)

# Load TF-IDF vectorizer
with open("tfidf_vectorizer.pkl", "rb") as f:
    vectorizer = pickle.load(f)

def retrieve_context(query, k=3):
    query_vec = vectorizer.transform([query]).toarray().astype("float32")
    _, indices = index.search(query_vec, k)
    return "\n".join([texts[i] for i in indices[0]])

print("🤖 RAG Chatbot (TF-IDF + Gemini 2.5 Flash)")
print("Type 'exit' to stop")

while True:
    user_query = input("\nYou: ")
    if user_query.lower() == "exit":
        break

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

    print("Bot:", response.text)
