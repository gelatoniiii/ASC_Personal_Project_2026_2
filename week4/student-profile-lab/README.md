# 4주차 실행용 프로젝트

학생 본인 학사정보 조회와 관리자 성적 수정 기능에 메모리 기반 로그인 제한을 추가한 Flask 실습 앱이다. 자세한 진행 내용은 [4주차 보고서](../README.md)에 정리했다.

## 처음 실행할 때

이 폴더에서 가상환경을 만들고 의존성을 설치한다. 기존 원본 앱의 DB·가상환경을 복사하지 않는다. Python 3.10 이상을 사용한다.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe app.py
```

Ubuntu/WSL:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m flask --app app seed-demo
.venv/bin/python app.py
```

`seed-demo`에서 로컬 실습용 비밀번호를 두 번 숨김 입력한다. 새로 만드는 학생·관리자 계정에 적용하며, 이미 있는 계정의 비밀번호는 바꾸지 않는다. 웹 요청만으로는 데모 계정이 생성되지 않는다. `http://127.0.0.1:5000`에 접속하고 종료할 때 실행 터미널에서 `Ctrl+C`를 누른다.

| 역할 | 가상 이메일 |
| --- | --- |
| 학생 | `student01@example.test` ~ `student04@example.test` |
| 관리자 | `admin01@example.test` |

DB는 이 폴더의 `instance/students.sqlite3`에 생성한다. `users`, `profiles`, `courses`, `enrollments` 네 테이블을 사용한다. 실제 DB와 백업, 비밀번호, 세션 키는 제출하지 않는다.

## 테스트

```powershell
.\.venv\Scripts\python.exe -m pytest --capture=sys -q -p no:cacheprovider tests
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -q
node --test tests/test_history_privacy.cjs
```

WSL에서는 Python 경로를 `.venv/bin/python`으로 바꿔 실행한다. pytest의 경로 인자는 대괄호가 있는 상위 경로 대신 위처럼 `tests`를 지정한다. 자동 테스트는 임시 DB를 만들며 실습 DB를 사용하지 않는다. Node.js가 있을 때 마지막 테스트를 실행할 수 있다.

## 주요 코드

`app.py`는 기존 CSRF 검사를 통과한 로그인 POST에서 계정·IP 제한을 먼저 확인한다. 제한되지 않았을 때만 비밀번호를 검사하고 결과에 따라 실패를 집계하거나 해당 계정 기록을 지운다. `login_limits.py`는 최근 실패 시각과 제한 종료 시각을 메모리에 보관하며, 잠금으로 같은 프로세스의 동시 요청을 순서대로 처리한다.

처음 5회 실패까지는 200이고 그다음 요청부터 429다. IP는 최근 10분의 실패 30회를 기준으로 한다. 제한은 10분이며 중간 요청으로 연장하지 않는다. 정상 로그인은 IP 기록을 지우지 않는다. 서버 재시작 시 제한 기록이 사라지고, 다른 프로세스와 기록을 공유하지 않는다.
