# ASC Personal Project 2026 2

황서영(team10_03)의 ASC 개인 프로젝트 3주차 공개 제출본입니다.

대학 학사관리 모의 환경에서 학생 본인 학사정보 조회, 관리자 학생 조회·성적 수정 및 인증·권한·세션 보호를 구현했습니다. 모든 시연 데이터는 가상 데이터입니다.

- 현재 앱: [student-profile-lab](student-profile-lab/README.md)
- 검증 기록: [VERIFICATION.md](student-profile-lab/VERIFICATION.md)
- 진행 기록: [NEXT_TASKS.md](NEXT_TASKS.md)
- 기능과 DB 구조: [현재앱_기능과_데이터구조.md](student-profile-lab/현재앱_기능과_데이터구조.md)

## 처음 실행하기 WSL

```bash
cd student-profile-lab
python3 -m venv .venv-wsl
.venv-wsl/bin/python -m pip install -r requirements-dev.txt
.venv-wsl/bin/python -m flask --app app seed-demo
.venv-wsl/bin/python app.py
```

seed-demo에서 이 복제본에 사용할 새 데모 비밀번호를 직접 입력합니다. 브라우저에서 http://127.0.0.1:5000 을 엽니다. 종료는 Ctrl+C입니다.

## 테스트

```bash
.venv-wsl/bin/python -m pytest -q tests
.venv-wsl/bin/python -m unittest discover -s tests -v
node tests/test_history_privacy.cjs
```

기존 검증 기록의 최신 WSL 결과는 81 passed, 2 subtests passed입니다. 공개본 준비 작업에서 전체 앱 테스트를 재실행하지 않았습니다. 브라우저 확인 범위와 제한은 검증 기록에 명시되어 있습니다.

## 공개 범위

최신 앱 소스, 템플릿, 스타일·스크립트, 테스트, 의존성과 3주차 진행 문서를 포함합니다. 로컬 DB·백업·가상환경·캐시·개인 환경 설정 및 기존 로컬 데모 비밀번호는 제외했습니다. 앱 코드와 테스트는 원본 그대로이며 앱 README만 공개 실행 안내에 맞게 정리했습니다.

작업 기록은 과거 단계별 이력을 포함합니다. 현재 완료 상태는 문서 앞부분의 최신 기록을 기준으로 확인합니다. 원본 PC의 기존 DB와 비밀번호는 포함하지 않으며 위 초기화는 새로 받은 공개본에서만 수행합니다.