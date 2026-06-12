from flask import Flask, request, jsonify
from flask_cors import CORS
import faiss
import json
import pickle
import numpy as np
import os
import stripe
from dotenv import load_dotenv
from google import genai

# Load env
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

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

@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return jsonify({}), 200

    data = request.json
    if not data or not data.get("message"):
        return jsonify({"error": "Missing message"}), 400

    user_query = data["message"]

    context = retrieve_context(user_query)

    prompt = f"""You are a helpful support assistant for Shipcube, a 3PL warehousing and fulfillment company.
First, try to answer using the context below.
If the context does not contain relevant information, answer using your general knowledge.

Context:
{context}

Question:
{user_query}
"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return jsonify({"answer": response.text})
    except Exception as e:
        print("Gemini error:", e)
        return jsonify({"answer": "I'm having trouble reaching the AI right now. Please try again in a moment."}), 503

# Home route
@app.route("/")
def home():
    return "Backend is running ✅"


@app.route("/create-checkout-session", methods=["POST"])
def create_checkout_session():
    data = request.json
    price_id = data.get("priceId")
    if not price_id:
        return jsonify({"error": "Missing priceId"}), 400

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="subscription",
            success_url=request.host_url + "success?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=request.host_url + "cancel",
        )
        return jsonify({"url": session.url})
    except stripe.error.StripeError as e:
        return jsonify({"error": str(e.user_message)}), 400


@app.route("/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except ValueError:
        return jsonify({"error": "Invalid payload"}), 400
    except stripe.error.SignatureVerificationError:
        return jsonify({"error": "Invalid signature"}), 400

    event_type = event["type"]
    if event_type == "checkout.session.completed":
        session = event["data"]["object"]
        print(f"[Stripe] Subscription started: customer={session.get('customer')} session={session['id']}")
    elif event_type == "customer.subscription.deleted":
        sub = event["data"]["object"]
        print(f"[Stripe] Subscription cancelled: {sub['id']}")
    elif event_type == "invoice.payment_failed":
        invoice = event["data"]["object"]
        print(f"[Stripe] Payment failed: customer={invoice.get('customer')}")

    return jsonify({"status": "ok"})


@app.route("/success")
def payment_success():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Subscription Activated – Shipcube</title>
  <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap" rel="stylesheet"/>
  <style>
    body { font-family: 'Poppins', sans-serif; background: #f4f6f9; display: flex; align-items: center;
           justify-content: center; min-height: 100vh; margin: 0; }
    .card { background: #fff; border-radius: 20px; padding: 56px 48px; text-align: center;
            box-shadow: 0 8px 40px rgba(13,27,62,0.12); max-width: 440px; }
    .icon { font-size: 3.5rem; margin-bottom: 16px; }
    h1 { font-size: 1.75rem; font-weight: 800; color: #0d1b3e; margin-bottom: 12px; }
    p  { color: #6b7280; line-height: 1.7; margin-bottom: 28px; }
    a  { display: inline-block; background: #f5c518; color: #0d1b3e; font-weight: 700;
         padding: 12px 28px; border-radius: 10px; text-decoration: none;
         transition: background 0.2s; }
    a:hover { background: #d4a800; }
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">✅</div>
    <h1>Subscription Activated!</h1>
    <p>Welcome to Shipcube. Your plan is now active and you'll receive a confirmation email shortly.</p>
    <a href="/">← Back to Home</a>
  </div>
</body>
</html>"""


@app.route("/cancel")
def payment_cancel():
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Payment Cancelled – Shipcube</title>
  <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap" rel="stylesheet"/>
  <style>
    body { font-family: 'Poppins', sans-serif; background: #f4f6f9; display: flex; align-items: center;
           justify-content: center; min-height: 100vh; margin: 0; }
    .card { background: #fff; border-radius: 20px; padding: 56px 48px; text-align: center;
            box-shadow: 0 8px 40px rgba(13,27,62,0.12); max-width: 440px; }
    .icon { font-size: 3.5rem; margin-bottom: 16px; }
    h1 { font-size: 1.75rem; font-weight: 800; color: #0d1b3e; margin-bottom: 12px; }
    p  { color: #6b7280; line-height: 1.7; margin-bottom: 28px; }
    a  { display: inline-block; background: #0d1b3e; color: #f5c518; font-weight: 700;
         padding: 12px 28px; border-radius: 10px; text-decoration: none;
         transition: background 0.2s; }
    a:hover { background: #1a3060; }
  </style>
</head>
<body>
  <div class="card">
    <div class="icon">❌</div>
    <h1>Payment Cancelled</h1>
    <p>No charge was made. You can go back and choose a plan whenever you're ready.</p>
    <a href="/">← Back to Home</a>
  </div>
</body>
</html>"""


if __name__ == "__main__":
    app.run(debug=False)