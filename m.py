from google import genai
from dotenv import load_dotenv
import os

# Load API key
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# List models
for model in client.models.list():  # Pager object
    print(f"Model Name: {model.name}")
    print(f"Supported Actions: {model.supported_actions}")
    print("-----------")
