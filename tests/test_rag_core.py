"""travel-mini 단위 테스트 (12/22 GitHub Actions CI에서 자동으로 돌린다) · 모델 없이 순수 파이썬 함수만 검사

실행:  pytest -q        (travel-mini 폴더에서)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from rag_core import load_documents, split_text, top_k, build_prompt  # noqa: E402  (경로를 넣은 뒤 가져온다)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def test_load_documents():
    docs = load_documents(DATA_DIR)
    assert len(docs) == 11                                   # 여행 문서 11개
    assert all(name.endswith(".txt") for name, _ in docs)


def test_split_text_keeps_size():
    text = "\n\n".join(["가" * 150] * 6)
    chunks = split_text(text, size=400)
    assert len(chunks) == 3                                  # 150자 문단 2개씩 묶인다
    assert all(len(c) <= 400 for c in chunks)


def test_top_k_order():
    matrix = [[1, 0], [0, 1], [0.7, 0.7]]
    picked = top_k([1, 0], matrix, k=2)
    assert [i for i, _ in picked] == [0, 2]                  # 가장 비슷한 순서


def test_build_prompt_has_source_and_question():
    prompt = build_prompt("조식 호텔?", [("한국_제주_패키지.txt", "조식 포함")])
    assert "[한국_제주_패키지.txt]" in prompt and prompt.endswith("조식 호텔?")
