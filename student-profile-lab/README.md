# Flask 학사관리 로컬 실습 — 3주차

학생은 본인 프로필·학기별 수강·성적을 조회하고, 관리자는 전체 학생 조회와 성적 수정을 수행하는 Flask·SQLite 학습 프로젝트입니다. 데이터는 실습용 가상 정보입니다.

## 3주차 진행 결과

| 단계 | 진행 내용 | 상태 |
| --- | --- | --- |
| STEP 1 | 원본 코드·DB 네 테이블 분석, 구현 범위 확정 | 완료 |
| STEP 2 | 학생 본인 프로필·수강 과목·학기별 내역·성적 조회 | 완료 |
| STEP 3 | 공통 로그인·로그아웃, DB 기반 역할·세션 검사 | 완료 |
| STEP 4 | 관리자 전체 학생 목록·학생별 학사정보 상세 조회 | 완료 |
| STEP 5 | 관리자 성적 수정 및 입력·저장 결과 검증 | 완료 |
| STEP 6 | 인증·권한·데이터 접근 보안 시험, 실제 DB 인증 버전 적용, 사용자 수동 확인 | 완료 |
| STEP 7 | README·기능/데이터구조·검증·진행 문서 정리 | 완료 |

완료 근거와 과거 이력은 [VERIFICATION.md](VERIFICATION.md), [NEXT_TASKS.md](../NEXT_TASKS.md)에 기록합니다. 상세 설계는 [현재앱_기능과_데이터구조.md](현재앱_기능과_데이터구조.md)를 참고합니다. 회원가입·학생 정보·과목·수강 관리 화면은 이번 범위에 포함하지 않습니다.

## 실행 (WSL 권장)

기존 프로젝트와 가상환경을 그대로 사용합니다. 우분투 터미널에서 다음 명령을 한 줄씩 실행합니다.

```bash
cd student-profile-lab
.venv-wsl/bin/python app.py
```

브라우저에서 <http://127.0.0.1:5000>을 엽니다. 종료는 실행 터미널에서 `Ctrl+C`를 누릅니다. 서버는 이 컴퓨터의 `127.0.0.1:5000`에서만 실행합니다.

Windows PowerShell에서는 기존 Windows 가상환경을 사용합니다.

```powershell
Set-Location student-profile-lab
.\.venv\Scripts\python.exe app.py
```

기존 환경의 패키지가 누락된 경우에만 WSL은 `.venv-wsl/bin/python -m pip install -r requirements-dev.txt`, Windows는 `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt`를 실행합니다. 개발 의존성 파일은 Flask와 pytest를 함께 설치합니다. WSL과 Windows 가상환경은 서로 공유하거나 재생성하지 않습니다.

## 데모 로그인

| 역할 | 이메일 | 비밀번호 |
| --- | --- | --- |
| 학생 | `student01@example.test` ~ `student04@example.test` | seed-demo 실행 시 직접 지정한 비밀번호 |
| 관리자 | `admin01@example.test` | 사용자가 재설정한 비밀번호 |


```bash
.venv-wsl/bin/python -m flask --app app seed-demo
```

초기 가상 데이터는 학생 4명·관리자 1명·과목 5개·수강 12개이며, 기존 DB가 있으면 먼저 백업합니다.

## 기능과 주요 경로

| 메서드·경로 | 역할·동작 |
| --- | --- |
| `GET /` | 비로그인은 로그인, 학생은 본인 프로필, 관리자는 관리자 홈으로 이동 |
| `GET, POST /login` | 로그인 화면·인증 처리 |
| `GET /me` | 로그인한 계정의 본인 프로필; 프로필이 없으면 로그인으로 이동 |
| `GET /me/academic` | 학생 본인의 학기별 수강 과목·성적 조회 |
| `GET /admin` | 관리자 홈 |
| `GET /admin/students` | 관리자 전체 학생 목록 |
| `GET /admin/students/<student_id>` | 관리자 학생별 프로필·수강·성적 상세 |
| `POST /admin/students/<student_id>/enrollments/<enrollment_id>/grade` | 관리자 성적 수정 |
| `POST /logout` | 로그아웃·해당 사용자의 기존 세션 무효화 |

비로그인은 보호 페이지에서 `/login`으로 이동하고, 로그인한 학생의 관리자 접근은 403입니다. 관리자는 학생 전용 `/me/academic`에 접근할 수 없습니다. POST는 CSRF를 먼저 검사하므로 토큰이 없거나 잘못되면 인증·역할과 무관하게 400입니다.

학생은 프로필의 **내 수강 과목과 성적**, 관리자는 **전체 학생 목록 → 상세 조회**로 이동합니다. 학사정보는 학기 내림차순으로 표시하며, 성적 NULL은 “미입력”으로 표시합니다. 관리자 상세에서는 프로필·수강 내역이 없는 경우도 안내합니다.

## 경로와 데이터

실제 DB는 `instance/students.sqlite3`입니다. 참고본 `../references/student-profile-lab-week3`와 구분합니다.

| 테이블 | 컬럼·역할 |
| --- | --- |
| `users` | `id`, `email`, `password_hash`, `role`, `auth_version`: 계정·역할·인증 버전 |
| `profiles` | `user_id`, `display_name`, `department`, `phone`: 이름·학과·연락처 |
| `courses` | `id`, `code`, `title`, `credits`: 과목 코드·이름·학점 |
| `enrollments` | `id`, `user_id`, `course_id`, `semester`, `grade`: 학생별 수강·학기·성적 |

`profiles.user_id`와 `enrollments.user_id`는 `users.id`, `enrollments.course_id`는 `courses.id`를 참조합니다. 같은 학생·과목·학기의 중복 수강은 금지하며, 다른 학기의 재수강은 가능합니다. 이름·학과는 `profiles`에 저장하며 과목명을 바꾸면 해당 과목을 수강하는 모든 학생에게 반영됩니다.

## 인증·권한과 성적 수정

- 학생 조회는 URL로 받은 ID가 아닌 서명된 세션의 `user_id`로 본인을 식별합니다. 매 요청 DB의 사용자·역할·`auth_version`을 다시 확인하고 공통 `login_required`·`roles_required`로 접근을 제한합니다.
- 성적 수정은 관리자 POST·CSRF 검증 후 대상 학생·수강 소유 관계·과목 연결·ID 범위·허용 성적을 확인합니다. 트랜잭션에서 해당 성적만 수정하고 저장 행 수·값을 검증한 뒤 커밋 성공을 알립니다. 실패하면 롤백하며 GET으로는 변경하지 않습니다.
- 허용 성적은 `A+`, `A0`, `B+`, `B0`, `C+`, `C0`, `D+`, `D0`, `F`입니다. 빈 문자열은 미입력(NULL), 필드 누락·중복·공백·목록 밖 값은 400입니다.
- 로그아웃은 DB의 인증 버전을 증가시킨 뒤 쿠키를 비워 해당 사용자의 모든 기존 세션을 무효화합니다. 다른 사용자는 유지합니다. 앱 재시작 시에는 서명 키가 바뀌므로 모든 사용자가 다시 로그인해야 합니다.
- SQL 입력은 파라미터 바인딩, 비밀번호는 Werkzeug 해시를 사용합니다. Jinja 자동 이스케이프, HttpOnly·SameSite=Lax 쿠키, 동적 응답 `Cache-Control: no-store`와 보안 헤더를 적용합니다. 로컬 HTTP 실습용으로 Secure 쿠키는 꺼져 있으며 운영 배포 구성은 아닙니다.

로그인된 화면에는 `static/history-privacy.js`가 적용되어 화면을 떠날 때 내용을 가리고, bfcache 복원 시 새 요청으로 서버 인증을 다시 확인합니다. 사용자는 로그아웃 후 뒤로 가기에서 **개인정보가 보이지 않음**을 확인했습니다. 스크립트 자체의 실제 Chrome 복원 효과와 JavaScript 비활성 환경은 별도 미확인 사항이며, 서버 인증 검사를 대신하지 않습니다. 선택적 진단 절차는 [검증 문서](VERIFICATION.md#브라우저-재검증-순서)에 있습니다.

## DB 업데이트·비밀번호 재설정

현재 DB에는 `auth_version`이 적용되어 있습니다. 이전 스키마를 가진 DB에만 변경 승인 후 서버를 종료하고 다음을 실행합니다.

```bash
.venv-wsl/bin/python -m flask --app app migrate-auth-version
```

백업 후 컬럼 하나를 추가하며 기존 데이터는 보존합니다. 이미 적용된 DB는 변경하지 않습니다. 컬럼이 없으면 앱은 503으로 차단하므로 DB를 재생성하지 말고 적용 여부를 확인합니다. 스키마 변경 전후에는 파일 해시가 달라지므로 백업과 기존 컬럼 값·행 수·관계로 보존 여부를 검증합니다.

비밀번호를 잊었다면 대상에 맞는 명령을 실제 우분투 터미널에서 실행합니다.

```bash
# 지정 관리자 1명
.venv-wsl/bin/python -m flask --app app reset-admin-password

# 지정 로컬 학생 4명에게 공통 새 비밀번호 설정
.venv-wsl/bin/python -m flask --app app reset-student-passwords
```

새 비밀번호를 숨김 입력·확인 입력하며 화면에 문자가 보이지 않는 것이 정상입니다. 명령은 먼저 백업하고 대상 계정의 해시·인증 버전만 변경해 기존 세션을 무효화합니다. 다른 정보 보존을 검증하며 오류 문구가 나오면 백업 위치와 함께 확인합니다. 학생 CLI의 커밋 후 검증 오류는 변경이 이미 저장된 상태일 수 있으므로 임의 반복하지 않습니다. 비밀번호는 명령줄 인수·파일·환경변수·채팅으로 전달하지 않습니다. DB와 백업에는 계정 정보가 포함되므로 외부에 공개하지 않습니다.

## 자동 테스트와 확인 결과

테스트는 임시 DB에서 실행하며 실제 학생·성적·계정을 변경하지 않습니다. WSL의 앱 폴더에서:

```bash
.venv-wsl/bin/python -m pytest -q tests
.venv-wsl/bin/python -m unittest discover -s tests -v
node tests/test_history_privacy.cjs
```

Windows PowerShell의 앱 폴더에서는:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

주요 검증은 본인 데이터 분리, 역할 위조·변경·삭제 계정, CSRF·SQL 형태 입력, 관리자 조회·성적 수정·롤백, 로그아웃 쿠키 재사용, 별도 프로세스·다중 세션, DB 마이그레이션·백업·비밀번호 재설정입니다. Node 시험은 화면 이벤트 모의 시험이며 실제 브라우저 시험을 대신하지 않습니다.

2026-11-15 기존 WSL 기록의 최신 전체 pytest는 **81 passed, 2 subtests passed (53.06초)**입니다. 사용자는 Windows unittest OK와 학생·관리자 로그인·조회·학생 관리자 접근 403·로그아웃 후 로그인 이동·뒤로 가기 개인정보 미노출을 확인했습니다. 이 수동 보고를 이후 모든 코드 변경의 재검증 결과로 확대하지 않습니다. 이번 README 수정에서는 앱 테스트를 재실행하지 않았으며, 단계별 실행 명령·환경·결과와 제한은 [VERIFICATION.md](VERIFICATION.md)를 참고합니다.
