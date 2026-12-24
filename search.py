import os, json, time, math
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from loader import load_chunks

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
EMBED_MODEL = "gemini-embedding-2"
CACHE = Path("embeddings_cache.json")

def embed(text):
    last_error = None
    for attempt in range(5):
        try:
            r = client.models.embed_content(model=EMBED_MODEL, contents=text)
            return r.embeddings[0].values
        except Exception as e:
            last_error = e
            print(f"Embedding attempt {attempt + 1} failed: {e}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Embedding failed after retries: {last_error}")

def build_index():
    chunks = load_chunks()
    if CACHE.exists():
        vectors = json.loads(CACHE.read_text())
        if len(vectors) == len(chunks):
            for c, v in zip(chunks, vectors):
                c["vector"] = v
            return chunks
    for c in chunks:
        c["vector"] = embed(f'{c["doc_id"]} - {c["heading"]}\n{c["text"]}')
        time.sleep(0.7)
    CACHE.write_text(json.dumps([c["vector"] for c in chunks]))
    return chunks


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

def search(question, index, k=4):
    qv = embed(question)
    scored = [(cosine(qv, c["vector"]), c) for c in index]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:k]

if __name__ == "__main__":
    index = build_index()
    for q in [
        "How many days of annual leave do I get after my probation ends?",
        "Can I bring my dog to the office?",
    ]:
        print("\nQ:", q)
        for score, c in search(q, index):
            print(round(score, 3), c["doc_id"], "section", c["section"], "-", c["heading"])
