"""travel-mini 화면 (Streamlit) · 24일차 [예제 108] compose 로 백엔드 컨테이너와 함께 띄운다

  - BACKEND_URL 환경 변수로 백엔드 주소를 받는다
      compose 안에서:   http://backend:8000   (서비스 이름이 곧 주소)
      도커 없이 확인:   BACKEND_URL=http://127.0.0.1:80XX streamlit run app.py --server.port 85XX
"""
import os
import time
import requests
import streamlit as st

BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="travel-mini", page_icon="🧳")
st.title("🧳 travel-mini 여행 상담")
st.caption("Streamlit 컨테이너 → " + BACKEND_URL + "/chat → 백엔드 컨테이너 → 서버의 Ollama")

with st.sidebar:
    try:
        info = requests.get(BACKEND_URL + "/health", timeout=3).json()
        if info.get("ollama") == "ready":
            st.success("백엔드 연결됨 · 조각 " + str(info["chunks"]) + "개")
        else:
            st.warning("백엔드는 켜졌지만 모델 서버(Ollama)에 아직 연결되지 않았습니다")
        st.caption("백엔드 컨테이너: " + info.get("host", ""))
    except requests.exceptions.RequestException:
        st.error("백엔드에 연결할 수 없습니다 · " + BACKEND_URL)
    st.caption("연습 질문")
    st.markdown("- 조식이 포함된 제주 호텔은 어디인가요?\n- 어르신이 오래 서서 기다리기 힘든데 피해야 할 상품은?")

if "history" not in st.session_state:
    st.session_state.history = []
for message in st.session_state.history:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])

question = st.chat_input("질문을 입력하세요")
if question:
    st.session_state.history.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        start = time.time()
        with st.spinner("답을 만드는 중입니다..."):
            response = requests.post(BACKEND_URL + "/chat", json={"question": question}, timeout=600)
        if response.status_code != 200:
            st.error(response.json().get("detail", "오류가 났습니다 (" + str(response.status_code) + ")"))
            st.stop()
        data = response.json()
        waited = format(time.time() - start, ".1f")
        text = (data["answer"] + "\n\n`출처 " + ", ".join(data["sources"])
                + " · 서버 처리 " + str(data["seconds"]) + "초 · 화면에서 기다린 시간 " + waited + "초`")
        st.markdown(text)
    st.session_state.history.append({"role": "assistant", "text": text})
