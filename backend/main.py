"""travel-mini 백엔드 (FastAPI) · 24일차 [예제 107] Docker로 감쌀 가벼운 RAG 서버

  - 서버를 켤 때 data 폴더 문서를 조각으로 나누고, Ollama(bge-m3)로 임베딩해 메모리에 둔다 (벡터 DB · 재순위 없음 → 이미지가 가볍다)
  - POST /chat: 질문 → 임베딩 → 비슷한 조각 3개 → qwen3.5:4b 답변 → 답 · 출처 · 걸린 시간
  - 컨테이너 안에서는 8000번 포트로 켜지고, 바깥(H200)에서는 docker run -p 81XX:8000 으로 내 Docker 포트에 연결한다
  - 설정은 환경 변수로 받는다:  OLLAMA_URL (컨테이너에서는 수업용 Ollama 컨테이너 주소) · DATA_DIR (문서 폴더)
  직접 실행(도커 없이 확인):  cd backend && DATA_DIR=../data uvicorn main:api --port 80XX
"""
import os
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage

from rag_core import load_documents, split_text, top_k, build_prompt, ANSWER_SYSTEM

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")    # 컨테이너에서는 http://sdt-ollama-class:11434
DATA_DIR = os.environ.get("DATA_DIR", "/data")                         # 이미지 안 문서 폴더 (Dockerfile 이 /data 로 복사)
MODEL = "qwen3.5:4b"
EMBEDDING_MODEL = "bge-m3"

llm = ChatOllama(model=MODEL, base_url=OLLAMA_URL, temperature=0, reasoning=False,
                 num_predict=1024, num_ctx=8192, keep_alive="15m")
embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, base_url=OLLAMA_URL)
store = {"chunks": [], "vectors": []}                                  # [(파일 이름, 조각 글)], 조각 벡터


def log(text):
    print("[" + time.strftime("%H:%M:%S") + "] " + text, flush=True)


def build_store():
    # 문서 → 조각 → 임베딩 (서버를 켤 때 한 번)
    start = time.time()
    chunks = [(name, piece) for name, text in load_documents(DATA_DIR) for piece in split_text(text)]
    vectors = embeddings.embed_documents([piece for _, piece in chunks])   # Ollama 연결이 안 되면 여기서 오류
    store["chunks"], store["vectors"] = chunks, vectors                     # 성공했을 때만 저장한다
    log("[준비] 문서 조각 " + str(len(chunks)) + "개 임베딩 완료 · " + format(time.time() - start, ".1f") + "초 · Ollama " + OLLAMA_URL)


class ChatRequest(BaseModel):
    question: str = Field(..., description="여행사 상담 질문", examples=["조식이 포함된 제주 호텔은 어디인가요?"])


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]
    seconds: float


OLLAMA_HELP = "컨테이너라면 --network sdt-class-net 으로 붙였는지, 강사의 sdt-ollama-class 가 켜져 있는지 확인하세요"


def try_build_store():
    # Ollama 에 연결해 문서를 준비한다. 연결이 안 되어도 서버는 켜진 채로 두고(/health · /docs 는 동작) 안내만 남긴다
    try:
        build_store()
        return True
    except Exception as error:
        log("[안내] Ollama(" + OLLAMA_URL + ")에 연결되지 않았습니다: " + type(error).__name__)
        log("       " + OLLAMA_HELP)
        return False


@asynccontextmanager
async def lifespan(app):
    try_build_store()                                                   # 서버가 켜질 때 한 번 시도 (실패해도 서버는 켜진다)
    yield


api = FastAPI(title="travel-mini API", description="Docker 실습용 가벼운 여행사 RAG 서버", version="1.0", lifespan=lifespan)


@api.get("/health", summary="서버 상태 확인")
def health():
    # ollama: 문서 준비가 끝났으면 ready, 아직 Ollama 에 연결되지 않았으면 not_connected
    return {"version": "1.2", "status": "ok", "ollama": "ready" if store["chunks"] else "not_connected", "chunks": len(store["chunks"]),
            "ollama_url": OLLAMA_URL, "host": os.environ.get("HOSTNAME", "")}


@api.post("/chat", response_model=ChatResponse, summary="질문하고 답 받기")
def chat(request: ChatRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="질문이 비어 있습니다.")
    if not store["chunks"] and not try_build_store():                   # 켤 때 연결이 안 됐으면 지금 한 번 더 시도
        raise HTTPException(status_code=503, detail="모델 서버(Ollama)에 연결되지 않았습니다. " + OLLAMA_HELP)
    log("[요청] " + question)
    start = time.time()
    picked = top_k(embeddings.embed_query(question), store["vectors"], k=3)
    chunks = [store["chunks"][i] for i, _ in picked]
    answer = llm.invoke([SystemMessage(ANSWER_SYSTEM), HumanMessage(build_prompt(question, chunks))]).content.strip()
    sources = sorted({name for name, _ in chunks})
    seconds = round(time.time() - start, 1)
    log("[응답] " + str(seconds) + "초 · 출처 " + ", ".join(sources))
    return ChatResponse(question=question, answer=answer, sources=sources, seconds=seconds)
