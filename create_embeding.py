import json
import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

# Load knowledge base
with open("knowledge_base.json", "r") as f:
    data = json.load(f)

texts = [
    f"{item['question']} {item['answer']} {item['department']}"
    for item in data
]

# TF-IDF embeddings (NO TORCH)
vectorizer = TfidfVectorizer()
tfidf_vectors = vectorizer.fit_transform(texts).toarray()

# Create FAISS index
dimension = tfidf_vectors.shape[1]
index = faiss.IndexFlatL2(dimension)
index.add(np.array(tfidf_vectors).astype("float32"))

# Save files
faiss.write_index(index, "kb_index.faiss")

with open("kb_texts.json", "w") as f:
    json.dump(texts, f)

with open("tfidf_vectorizer.pkl", "wb") as f:
    import pickle
    pickle.dump(vectorizer, f)

print("✅ TF-IDF embeddings created (NO TORCH, NO API)")
