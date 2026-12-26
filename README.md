# travel-mini2 · CI/CD 예제 (26일차)

D25 travel-mini 와 코드는 같고, **CI(검사) + CD(H200 배포)가 모두 들어간 deploy.yml** 을 더한 예제입니다.
deploy.yml 은 1기 예제 `4_CICD/ai-agent-deploy-project` 의 최종본(8/27 실제 배포 테스트)을 travel-mini 에 맞춘 것입니다.

## 어디서 무엇을 하나

| 어디서 | 무엇을 |
|---|---|
| 내 PC `travel-mini2` 폴더 | 코드 고치기 · `git push` · Runner(`run.cmd`) 켜 두기 · `ssh h200` 접속 |
| GitHub 내 저장소 | push 하면 Actions 탭에서 `test`(CI) → `deploy`(CD) 차례로 실행 |
| H200 | `~/llm/.h200-deploy/.env` 미리 두기 → 배포 결과 `~/llm/deploy/travel-mini` · 컨테이너 81XX · 86XX |

## 파일

```
travel-mini2/
├─ .github/workflows/deploy.yml   ← ci/deploy.yml 을 여기로 복사 (GitHub 가 읽는 자리)
├─ ci/deploy.yml                  ← deploy.yml 사본
├─ backend/  (main.py · rag_core.py · requirements.txt · Dockerfile)
├─ frontend/ (app.py · requirements.txt · Dockerfile)
├─ data/     (여행 문서 11개)
├─ tests/test_rag_core.py         ← CI 의 pytest 가 돌리는 단위 테스트 4개
├─ docker-compose.yml             ← CD 가 H200 에서 docker compose up -d --build 로 쓰는 파일
├─ setup.cfg                      ← flake8 기준 (한 줄 160자)
└─ .env.example · .gitignore · .dockerignore
```

## deploy.yml 의 두 job

1. **test (CI)** · `runs-on: ubuntu-latest` (GitHub 서버)
   코드 받기 → 파이썬 3.11 → `pip install flake8 pytest numpy` → `flake8 .` → `pytest -q`
   하나라도 실패하면 빨간 X 로 멈추고 deploy 는 실행되지 않습니다. (품질 관문)
2. **deploy (CD)** · `needs: test` · `runs-on: [self-hosted, Windows, X64, h200-deploy]` (내 PC Runner)
   H200 접속 확인 → 코드 받기 → `tar` 로 묶기 → `scp` 로 보내기 → 내 컨테이너 정리 · 풀기 · `.env` 복사
   → `docker compose up -d --build` → `docker compose ps` → `/health` 확인

## Runner 를 설치하기 전 (지금)

deploy 에는 `if: vars.H200_DEPLOY == 'on'` 이 있습니다. 저장소 변수 `H200_DEPLOY` 를 만들지 않으면
push 할 때 **test 만 돌고 deploy 는 건너뛰어(skipped)** 초록 체크로 끝납니다.

## Runner 를 설치한 뒤 (CD 실습)

1. 내 PC: `ssh h200` 이 비밀번호 없이 되는지 확인 (`ssh -o BatchMode=yes h200 "echo SSH_OK"`)
2. H200: `mkdir -p ~/llm/.h200-deploy` → 그 안에 `.env` (BACKEND_PORT=81XX · FRONTEND_PORT=86XX · COMPOSE_PROJECT_NAME)
3. GitHub: Settings → Actions → Runners 에서 Runner 등록 (라벨 `h200-deploy`) → 내 PC 에서 `run.cmd`
4. GitHub: Settings → Secrets and variables → Actions → Variables → `H200_DEPLOY` = `on`
5. 코드를 고쳐 push → Actions 에서 test → deploy 가 차례로 초록이 되는지 확인

## 내 서버에서 CI 를 먼저 해 보기

```bash
pip install flake8 pytest numpy
flake8 .        # 아무것도 안 나오면 통과
pytest -q       # 4 passed
```

`.env` 는 GitHub 에 올리지 않습니다 (`.gitignore`).
