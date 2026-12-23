"""
REST API cho trợ lý ngân hàng
=============================
  uvicorn api:app --app-dir src --port 8000      # tài liệu tại /docs

Biến môi trường:
  RAG_MODE      bm25 (mặc định, chỉ cần CPU) | hybrid (dense + rerank)
  EMBED_MODEL   mặc định BAAI/bge-m3
  MIN_SCORE     ngưỡng từ chối, chỉ có tác dụng ở chế độ hybrid
  LLM_BASE_URL  API kiểu OpenAI, ví dụ http://localhost:11434/v1; bỏ trống thì
                trả nguyên văn điều luật
  LLM_MODEL, LLM_API_KEY
  LLM_ROUTER    1 = để LLM chọn nhánh thay cho luật
"""

import logging
import os
import threading
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from agent import AgentAnswer, BankingAgent
from legal_pipeline import CFG, RemoteGenerator, Retriever, load_corpus

log = logging.getLogger("uvicorn.error")


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=1000,
                          examples=["Vay 500 triệu lãi 9%/năm trong 20 năm, mỗi tháng trả bao nhiêu?"])


class LockedRetriever:
    """Model trên GPU không chạy song song được; phần còn lại của agent thì có."""

    def __init__(self, retriever):
        self.retriever, self.lock = retriever, threading.Lock()

    def search_scored(self, question: str):
        with self.lock:
            return self.retriever.search_scored(question)


def build_agent() -> BankingAgent:
    env = os.environ.get
    mode = env("RAG_MODE", "bm25")
    if mode not in ("bm25", "hybrid"):
        raise SystemExit(f"RAG_MODE phải là bm25 hoặc hybrid, không phải {mode!r}")
    cfg = {**CFG, "embed_model": env("EMBED_MODEL", "BAAI/bge-m3")}
    retriever = Retriever(load_corpus(cfg["corpus_path"]), cfg, bm25_only=mode == "bm25")
    llm = None
    if env("LLM_BASE_URL"):
        llm = RemoteGenerator(env("LLM_BASE_URL"), env("LLM_MODEL", CFG["gen_model"]),
                              env("LLM_API_KEY", ""))
    return BankingAgent(LockedRetriever(retriever), llm,
                        min_score=float(env("MIN_SCORE", CFG["min_score"])),
                        llm_router=env("LLM_ROUTER") == "1")


def create_app(make_agent=build_agent) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.agent = make_agent()
        yield

    app = FastAPI(title="Trợ lý ngân hàng", version="1.0", lifespan=lifespan)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    # def thường (không async) để FastAPI chạy trong thread pool, không chặn /health
    @app.post("/ask", response_model=AgentAnswer)
    def ask(body: Ask, request: Request) -> AgentAnswer:
        rid, start = uuid.uuid4().hex[:8], time.perf_counter()
        try:
            out = request.app.state.agent.ask(body.question)
        except Exception:
            log.exception("[%s] lỗi", rid)
            raise HTTPException(500, f"Lỗi hệ thống, mã {rid}")
        # Không ghi nội dung câu hỏi: có thể chứa thông tin khách hàng
        log.info("[%s] route=%s outcome=%s %dms", rid, out.route, out.outcome,
                 (time.perf_counter() - start) * 1000)
        return out

    return app


app = create_app()
