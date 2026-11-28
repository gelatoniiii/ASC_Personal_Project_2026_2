# ASC 개인 프로젝트 — 학사관리 시스템

황서영(team10_03)의 ASC 개인 프로젝트 중간 보고 저장소다. Flask와 SQLite로 학생·관리자가 사용하는 학사관리 모의 환경을 만들고, 기능 구현과 보안 실험 과정을 주차별로 정리한다. 시연에는 가상 데이터를 사용한다.

## 주차별 진행 내용

| 주차 | 주요 내용 | 자료 |
| --- | --- | --- |
| 3주차 | 학생 본인 학사정보 조회, 관리자 학생 목록·상세 조회와 성적 수정, 인증·권한·세션 보호 | [3주차 프로젝트](student-profile-lab/README.md) |
| 4주차 | 반복 로그인 실패 제한, 보안 이벤트 기록, 적용 전후 비교와 검증 | [4주차 중간 보고서](week4/README.md) |

3주차 제출 코드는 `student-profile-lab/`, 4주차 제출 코드는 `week4/student-profile-lab/`에 구분해 보관한다. 기존 3주차 코드와 상세 기록은 그대로 유지하고, 이 README에서 전체 진행 상황을 안내한다.

## 4주차에서 다룬 내용

기존 로그인에서는 잘못된 비밀번호를 반복해서 입력해도 별도 제한이 없었다. 이를 확인한 뒤 계정별·IP별 실패 횟수를 집계하고, 기준을 넘으면 새 로그인을 잠시 제한하도록 구현했다.

- 최근 10분 안에 계정별 5회 또는 IP별 30회 실패하면 10분간 제한한다.
- 기준에 도달한 실패까지는 HTTP 200, 이후 요청은 정상 비밀번호여도 HTTP 429를 반환한다.
- `Retry-After`로 남은 시간을 안내하며, 제한 중 요청으로 횟수나 종료 시각을 늘리지 않는다.
- CSRF 검사를 통과한 로그인 POST만 집계한다. 정상 로그인은 해당 계정의 기록만 초기화한다.
- 성공·실패·제한 시작·차단 이벤트를 기록하되 비밀번호와 계정·IP 원문 등 민감정보는 로그에서 제외한다.

이번 제출 범위는 **로그인 제한을 메모리에 저장하던 단계까지**다. 학사정보는 기존 SQLite DB를 사용하지만, 로그인 제한 기록은 재시작하면 사라지고 여러 프로세스가 공유하지 않는다. 전환 직전 소스의 완전한 보관본이 없어 제출용 코드는 3주차 제출본과 4주차 구현·검증 기록을 기준으로 재구성했다.

### 보고서와 검증 자료

- [4주차 중간 보고서](week4/README.md)
- [실험 시나리오와 판단 기준](week4/EXPERIMENTS.md)
- [검증 결과와 확인 범위](week4/VERIFICATION.md)
- [4주차 실행 방법](week4/student-profile-lab/README.md)
- [3주차 검증 기록](student-profile-lab/VERIFICATION.md)
- [3주차 기능과 DB 구조](student-profile-lab/현재앱_기능과_데이터구조.md)

4주차 제출본은 Windows 임시 DB 환경에서 전체 unittest **94개**, Node.js 검사 **4개**가 통과했다. 당시 WSL 실험과 브라우저 수동 확인 결과는 검증 문서에 별도로 기록했다.

## 실행 방법

4주차 제출본을 처음 실행하는 경우 아래 순서로 진행한다. 이 폴더 전용 가상환경과 실습 DB를 사용한다.

### Windows PowerShell

```powershell
cd week4/student-profile-lab
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe app.py
```

### Ubuntu / WSL

```bash
cd week4/student-profile-lab
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m flask --app app seed-demo
.venv/bin/python app.py
```

`seed-demo`에서 새 가상 계정에 사용할 비밀번호를 숨김 입력한다. 학생 계정은 `student01@example.test`부터 `student04@example.test`까지, 관리자 계정은 `admin01@example.test`다. 기존 계정이 있으면 비밀번호를 덮어쓰지 않는다.

서버 실행 후 [http://127.0.0.1:5000](http://127.0.0.1:5000)에 접속한다. 종료할 때는 실행 터미널에서 `Ctrl+C`를 누른다. 테스트 명령과 자세한 설명은 [실행 안내](week4/student-profile-lab/README.md)에 정리했다.

## 제출 파일 범위

소스 코드, 화면 템플릿, 스타일·스크립트, 테스트와 보고 문서를 포함한다. 실제 로컬 DB, 백업, 가상환경, 개인 환경 설정과 기존 계정의 비밀번호는 포함하지 않는다.
