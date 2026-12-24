import re
from pathlib import Path

def load_chunks(folder="docs"):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        parts = re.split(r"^##\s+", text, flags=re.MULTILINE)
        for part in parts[1:]:
            heading, _, body = part.partition("\n")
            m = re.match(r"(\d+)\.\s*(.*)", heading.strip())
            if not m:
                continue
            chunks.append({
                "doc_id": path.stem,
                "section": m.group(1),
                "heading": m.group(2),
                "text": body.strip(),
            })
    return chunks

if __name__ == "__main__":
    chunks = load_chunks()
    print(len(chunks), "chunks")
    print(chunks[0])
