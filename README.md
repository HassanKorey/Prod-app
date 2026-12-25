# Company Policy Q&A Assistant (RAG with citations)

A small REST service that answers employee questions using only the 10 Kestrel Nova policy documents (fictional). Every answer cites the source text, and if the documents don't contain the answer, the service says so instead of guessing.

## Setup and run

```
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env       # Mac/Linux: cp .env.example .env
```
Put your Gemini API key in `.env` (`GEMINI_API_KEY=...`), then:
```
python main.py
```
The service listens on port 8000 (change with the `PORT` environment variable). The policy files are in `docs/`. On first start it embeds them (about 1-2 minutes) and caches the vectors in `embeddings_cache.json`; later starts take about a second.

## API

- `GET /health` returns `{"status": "ok"}`
- `POST /ask` with `{"question": "..."}` returns `question`, `answered`, `answer`, `citations` (`doc_id`, `section`, `quote`), as in API_CONTRACT.md.
- Invalid input returns 422 with `{"error": ...}`. Provider or internal failures return 500 with `{"error": ...}`, never a fake refusal.

```
Invoke-RestMethod -Uri http://localhost:8000/ask -Method Post -ContentType "application/json" -Body '{"question":"How much paternity leave do I get?"}'
```

## Models
- Generation: `gemini-3.5-flash-lite` (fallback: `gemini-3.5-flash`), temperature 0, JSON output
- Embeddings: `gemini-embedding-2` (3072 dimensions)

## Design choices and reasons
- **Chunking:** one chunk per numbered section (48 chunks). A section is one topic, so rules and their conditions stay together, and the section number needed for citations comes straight from the heading. Trade-off: sections vary in size.
- **Embedding input:** file name and heading are prepended to the text, which adds topic context to short sections.
- **Retrieval:** cosine similarity over an in-memory list, top 6 sections. Six leaves room for questions that span documents (travel plus expenses). A vector database would add complexity with no benefit at 48 chunks.
- **Refusal, two layers:** (1) if the best similarity is below 0.70, refuse without calling the model; observed scores were about 0.83 for answerable questions and about 0.68 for an unanswerable one. (2) Otherwise the model must return `answered: false` when the excerpts don't contain the answer. A score alone can't separate related-but-wrong text.
- **Citation verification:** the model supplies quotes, but code checks each quote appears word for word (Markdown and spacing ignored) in a retrieved chunk, and takes `doc_id` and `section` from that chunk, not from the model. During testing the model once returned a heading name instead of a section number. If no quote verifies, the service refuses. Trade-off: this can cause a wrong refusal if the model paraphrases.
- **Reliability:** generation retries with growing waits, then falls back to a second model. Embeddings are cached to disk because of free-tier limits. The index is built once at startup.
- **Prompt tuning from evaluation:** rules added to apply the policy to the user's figures, answer only what was asked, and keep citation tags out of answer text. Examples in the prompt use invented numbers so the fix generalises.

## Evaluation
`python evaluate.py` runs the 15 questions and writes `results.csv`.

- Correct answers: **[12]**
- Correct refusals: **[3]**
- Failures: **[0]**


## Limitations and improvements
- 15 of 15 on one run doesn't prove robustness; untested questions may behave differently.
- The 0.70 threshold is tuned on very few examples. With more data I would tune it on a labelled set.
- Dense retrieval can miss exact terms; hybrid keyword and vector search plus a reranker would help.
- The cache check only compares chunk counts. A hash of each chunk would detect edits.
- Quote verification is strict and can turn a good answer into a refusal.
- No rate limiting or authentication on the endpoint.
