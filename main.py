import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from search import build_index
from answer import answer_question

from pathlib import Path
from fastapi.responses import FileResponse



state = {}

@asynccontextmanager
async def lifespan(app):
    state["index"] = build_index()
    yield

app = FastAPI(lifespan=lifespan)

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v):
        if not v.strip():
            raise ValueError("question must not be blank")
        return v

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": "question is required and must be 1-1000 characters"},
    )

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask")
def ask(body: AskRequest):
    try:
        result = answer_question(body.question, state["index"])
        if not result:
            raise RuntimeError("no result produced")
        return result
    except Exception as e:
        print("ERROR:", e)
        return JSONResponse(
            status_code=500,
            content={"error": "internal failure while generating the answer"},
        )

@app.get("/")
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
