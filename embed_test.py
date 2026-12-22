import os, math
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

sentences = [
    "How do i reset my password?",
    "I forgot my login details",
    "The weather in Lagos is hot today",
]


vectors = []
for s in sentences:
    r = client.models.embed_content(
        model="gemini-embedding-2",
        contents=s,
    )
    vectors.append(r.embeddings[0].values)


def similarity(a,b):

    dot = sum(x*y for x,y in zip(a,b))
    return dot / (math.sqrt(sum(x*x for x in a))* math.sqrt(sum(y*y for y in b)))

print("Numbers per sentence", len(vectors[0]))
print("password vs login:", round(similarity(vectors[0], vectors[1]),3))
print("password vs weather:", round(similarity(vectors[0], vectors[2]),3))