"""travel-mini 백엔드의 RAG 핵심 함수 (모델이 없어도 테스트할 수 있는 부분은 순수 파이썬으로 분리)

  - load_documents(): data 폴더의 txt 문서를 읽는다
  - split_text():     문서를 조각(청크)으로 나눈다
  - top_k():          질문 벡터와 가장 비슷한 조각 k개를 고른다 (numpy 코사인 유사도, 벡터 DB 없이)
  - build_prompt():   근거 조각과 질문으로 모델에게 보낼 글을 만든다
  모델 호출(임베딩 · 답변)은 main.py 에서 Ollama로 합니다. 12/22 CI에서는 이 파일의 함수만 단위 테스트합니다.
"""
import os
import numpy as np


def load_documents(folder):
    # 입력: 폴더 경로 / 출력: [(파일 이름, 글)] 목록 (txt만, 이름순)
    docs = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".txt"):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                docs.append((name, f.read()))
    return docs


def split_text(text, size=400):
    # 입력: 문서 글, 조각 최대 글자 수 / 출력: 조각 목록 (빈 줄로 나눈 문단을 size 글자까지 이어 붙인다)
    chunks, current = [], ""
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        if current and len(current) + len(para) + 2 > size:
            chunks.append(current)
            current = para
        else:
            current = (current + "\n\n" + para) if current else para
    if current:
        chunks.append(current)
    return chunks


def top_k(query_vec, matrix, k=3):
    # 입력: 질문 벡터(1차원), 조각 벡터 행렬(조각 수 x 차원), k / 출력: [(조각 번호, 유사도)] 높은 순
    q = np.asarray(query_vec, dtype=float)
    m = np.asarray(matrix, dtype=float)
    scores = m @ q / (np.linalg.norm(m, axis=1) * np.linalg.norm(q) + 1e-12)
    order = np.argsort(-scores)[:k]
    return [(int(i), round(float(scores[i]), 4)) for i in order]


def build_prompt(question, chunks):
    # 입력: 질문, [(파일 이름, 조각 글)] / 출력: 모델에게 보낼 사람 메시지 (근거 → 질문 순서)
    context = "\n\n".join("[" + name + "]\n" + text for name, text in chunks)
    return "[참고 문서]\n" + context + "\n\n[질문]\n" + question


ANSWER_SYSTEM = (
    "참고 문서를 읽고 질문에 한국어로 답하세요.\n"
    "문서에 정답이 있으면 반드시 답변하세요.\n"
    "조건에 따라 답이 다르면 조건별로 설명하세요.\n"
    "관련 정보가 전혀 없을 때만 '제공된 문서에서 확인할 수 없습니다.'라고 답하세요.\n"
    "출처는 작성하지 마세요."
)
