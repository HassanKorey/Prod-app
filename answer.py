import json, re
from google.genai import types
from search import client, build_index, search

GEN_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
MIN_SCORE = 0.70
TOP_K = 6
REFUSAL = {"answered": False,
           "answer": "The policy documents do not contain information about this.",
           "citations": []}

PROMPT = """You answer employee questions using ONLY the policy excerpts below.
Rules:
- If the excerpts do not contain the answer, return answered=false. Never guess or use outside knowledge.
- If only part of the question is covered, answer only that part and say what is not covered.
- Every fact in your answer must be supported by a citation.
- Each citation quote must be copied EXACTLY, word for word, from the excerpt it came from.
- Cite every document you use.
- Answer only what was asked, in one to three sentences. Do not add unrelated rules.
- If the question gives specific figures or a situation, apply the rule to those figures and state the conclusion plainly, including any calculation (for example, a 10 percent fee on NGN 20,000 is NGN 2,000).
- Never write doc_id, section numbers or square-bracket tags inside the answer text. Citations are returned separately.
- Cite only the passages your answer actually relies on.
- In each citation, "section" must be the section NUMBER only, such as "3" (never the heading name), and "doc_id" must be copied exactly from the excerpt header.
Return JSON only:
{{"answered": true|false, "answer": "...", "citations": [{{"doc_id": "...", "section": "...", "quote": "..."}}]}}

EXCERPTS:
{context}

QUESTION: {question}"""

def norm(s):
    s = re.sub(r"[*#`_\-]", "", s)
    return re.sub(r"\s+", " ", s).strip()
    
def generate(prompt):
    last_error = None
    for model in GEN_MODELS:
        for attempt in range(3):
            try:
                return client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0, response_mime_type="application/json"),
                )
            except Exception as e:
                last_error = e
                print(f"{model} attempt {attempt + 1} failed: {e}")
                time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Model provider unavailable: {last_error}")

def clean(text):
    return re.sub(r"\s*\[[^\]]*(?:doc_id|section)[^\]]*\]", "", text).strip()

def answer_question(question, index):
    hits = search(question, index, k=TOP_K)
    if hits[0][0] < MIN_SCORE:
        return {"question": question, **REFUSAL}

    context = "\n\n".join(
        f'[doc_id={c["doc_id"]} | section={c["section"]} | {c["heading"]}]\n{c["text"]}'
        for _, c in hits
    )
    resp = generate(PROMPT.format(context=context, question=question))
    data = json.loads(resp.text)

    if not data.get("answered"):
        return {"question": question, **REFUSAL}

    good, seen = [], set()
    for cit in data.get("citations", []):
        q = norm(cit.get("quote", ""))
        if not q:
            continue
        ordered = sorted(hits, key=lambda h: h[1]["doc_id"] != cit.get("doc_id"))
        match = next((c for _, c in ordered if q in norm(c["text"])), None)
        if match is None:
            print("REJECTED CITATION:", cit)
            continue
        key = (match["doc_id"], match["section"], q)
        if key in seen:
            continue
        seen.add(key)
        good.append({"doc_id": match["doc_id"],
                     "section": match["section"],
                     "quote": cit["quote"]})

    if not good:
        return {"question": question, **REFUSAL}

    return {"question": question, "answered": True,
            "answer": clean(data["answer"]), "citations": good}

if __name__ == "__main__":
    index = build_index()
    for q in [
        "How many days of annual leave do I get after my probation ends?",
        "I stayed in a hotel costing NGN 70,000 per night on a domestic work trip. Is that within the limit, and who needs to approve my claim?",
        "Can I bring my dog to the office?",
        "What is the vesting schedule for employee stock options?",
    ]:
        print(json.dumps(answer_question(q, index), indent=2))
