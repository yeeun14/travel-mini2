# travel-mini 백엔드 이미지 · [예제 107] 빌드 단계를 둘로 나눈 Dockerfile (멀티 스테이지)
# 빌드:  docker build -t travel-mini-backend:$USER -f backend/Dockerfile .     (travel-mini 폴더에서, 마지막 점 = 빌드에 쓸 폴더)

# ---- 1단계 builder: 패키지 설치만 하는 단계 (pip 캐시 · 임시 파일은 이 단계에 남고 최종 이미지에는 들어가지 않는다)
FROM python:3.11-slim AS builder
WORKDIR /build
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- 2단계 runtime: 실행에 필요한 것만 가져온다 (설치된 패키지 + 코드 + 문서)
FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY backend/ /app/
COPY data/ /data/
ENV OLLAMA_URL=http://sdt-ollama-class:11434 \
    DATA_DIR=/data \
    PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "main:api", "--host", "0.0.0.0", "--port", "8000"]
