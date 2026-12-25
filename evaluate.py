import csv, time
from search import build_index
from answer import answer_question

def read_questions(path="test_questions.csv"):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    out = []
    for i, r in enumerate(rows, 1):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        out.append((r.get("id") or str(i), r["question"]))
    return out

def main():
    index = build_index()
    rows = []
    for qid, q in read_questions():
        print(f"\n[{qid}] {q}")
        try:
            res = answer_question(q, index)
            cites = ";".join(dict.fromkeys(f'{c["doc_id"]}#{c["section"]}' for c in res["citations"]))
            rows.append([qid, q, str(res["answered"]).lower(), res["answer"], cites, "", ""])
            print("   ", "ANSWERED" if res["answered"] else "REFUSED", "|", cites)
            print("   ", res["answer"])
        except Exception as e:
            rows.append([qid, q, "error", f"ERROR: {e}", "", "", "error during run"])
            print("    ERROR:", e)
        time.sleep(1)

    with open("results.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "question", "answered", "answer", "citations", "outcome", "notes"])
        w.writerows(rows)
    print("\nSaved results.csv")

if __name__ == "__main__":
    main()
