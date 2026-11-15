# AI 작업 공통 규칙

## README 간결화·3주차 전체 범위 대조 — 2026-11-15

- 사용자 요청에 따라 README.md의 실행·데모 로그인·경로와 데이터 설명을 간결하게 정리하고 STEP 1~7 진행 결과 표를 추가했다. 현재 구현의 기능·권한·주요 라우트·네 테이블 컬럼/관계·성적 수정·인증 버전·보안 검증·문서 정리 내용을 모두 포함했다.
- 실행은 기존 WSL .venv-wsl과 Windows .venv를 재사용하도록 안내했다. 명령을 줄별 코드 블록으로 표시하고 종료 방법 Ctrl+C를 추가했다. 일반 웹 요청이 데모 계정을 자동 생성한다는 과거 설명은 실제 initialize_database/seed-demo 코드에 맞춰 제거했다.
- 사용자가 이번 README에 명시적으로 요청한 로컬 학생 데모 비밀번호는 실제 학생 네 계정의 Werkzeug 해시와 읽기 전용 비교로 일치를 확인한 뒤 반영했다. 관리자 비밀번호는 기재하지 않았다. 기존 비밀번호 비기록 방침에 대한 이번 예외는 사용자가 요청한 README의 학생 로컬 데모 안내에 한정하며, 해시·다른 자격정보는 출력하지 않았다. 비밀번호가 바뀌면 문서도 갱신해야 함을 명시했다.
- 코드 app.py·static/history-privacy.js·의존성 파일·기존 검증 기록과 실제 DB 스키마(mode=ro)를 대조했다. AST 기반 검사로 라우트 9개와 CLI 4개가 README에 모두 포함됨을 확인했다. STEP 1~7 표 및 로컬 문서 링크 존재 검사 통과.
- 인용 결과는 기존 WSL 기록의 최신 전체 pytest 81 passed, 2 subtests passed in 53.06s와 사용자 Windows/브라우저 보고다. 이번 문서 변경에서는 앱 전체 테스트를 재실행하지 않았다. 사용자 정정 후 뒤로 가기 개인정보 미노출 결과와 추가 스크립트 실제 Chrome 효과의 미확인 제한을 구분했다.
- 수정 파일: README.md, 루트 NEXT_TASKS.md, VERIFICATION.md. 앱 코드·테스트·실제 DB·백업·참고본·가상환경은 변경하지 않았다. 실제 DB SHA256은 확인 전후 b022123b235a02e5c95275e64a6692a652f53e17bb3047771d9287adddf9fd70로 동일하다.
- 기존 STEP 1~7 완료 판정을 유지한다. 실제 학생 비밀번호의 현재 일치는 확인했지만 사용자가 reset-student-passwords를 언제 실행했는지나 변경 직전 백업 대비 보존 결과까지 이번 점검으로 확인한 것은 아니다. 과거 CLI 준비 기록을 임의로 실행 완료로 변경하지 않는다.

## 지정 로컬 학생 4명 비밀번호 재설정 명령 준비 — 2026-11-15

- 사용자 승인에 따라 `reset-student-passwords` CLI를 추가했다. 대상은 student01@example.test, student02@example.test, student03@example.test, student04@example.test로 고정하고 이메일별 정확히 1개 계정·DB student 역할·유효한 auth_version을 검증한다. 관리자와 임의 계정은 대상이 아니다.
- 실제 DB 사전 백업: `student-profile-lab/instance/students.backup-student-password-preparation-20261115-223904-617371.sqlite3`. SQLite backup API 사용, 전체 스키마·행 일치, integrity_check ok·foreign_key_check 위반 0 확인. 작업 후 실제 DB와 사전 백업의 전체 스키마·행 일치를 재확인했다. 실제 비밀번호 변경은 아직 실행하지 않았다.
- 사용자가 앱 폴더의 실제 우분투 터미널에서 `.venv-wsl/bin/python -m flask --app app reset-student-passwords`를 직접 실행하고 숨김 입력·확인 입력한다. 비TTY·숨김 입력 불가·빈 값·불일치 거부. 비밀번호를 코드·파일·인수·환경변수로 받거나 출력하지 않는다. 원문·해시는 문서와 출력에 기록하지 않는다.
- 실행 때 BEGIN IMMEDIATE로 다른 쓰기를 막고 최신 SQLite backup API 백업을 추가 생성해 경로를 출력한다. 단일 트랜잭션에서 학생별 별도 Werkzeug 해시 생성·저장, 각 auth_version +1, 네 비밀번호 해시 검증, 전체 테이블·스키마 보존과 무결성·외래키 확인 후 커밋한다. 커밋 전 실패는 전체 롤백하며 커밋 후 별도 연결로 전체 저장값·네 해시를 재검증한다. 커밋 후 불일치는 이미 커밋된 상태라고 명시한다.
- 변경 허용 범위는 네 학생의 password_hash·auth_version 총 8개 필드다. 관리자·이메일·이름·학과·전화번호·과목·수강·성적·스키마 보존. seed-demo·DB 재생성·스키마 변경·참고본 수정 없음. 이전 학생 이름·학과 변경 결과 유지.
- 수정 파일: app.py, tests/test_student_passwords.py, README.md, VERIFICATION.md, 루트 NEXT_TASKS.md. 관리자 기존 숨김 입력과 백업 함수에는 기본 동작을 유지하는 선택 인수만 추가해 재사용했다.
- 검증: 원본 WSL `.venv-wsl/bin/python -m pytest -q tests` → **81 passed, 2 subtests passed in 53.06s**, 종료 0. 새 학생 테스트 5개: 네 계정 새 비밀번호 로그인·기존 세션 차단·관리자 세션 유지·백업 및 나머지 값 보존·출력 비밀 미노출, 대상 누락/역할 오류, 네 번째 갱신 오류와 트리거 부수 변경 롤백, 백업/해시 검증 실패 롤백, 비TTY/비밀번호 옵션 거부. 기존 관리자 숨김 입력·불일치 검사도 통과. 실제 계정 비밀번호 대신 임시 DB와 무작위 테스트 자격정보만 사용했다.
- 초기 테스트에서 내부 sqlite3.Row 스냅샷 복제 오류로 성공 시험이 실패했고, 스키마를 tuple 목록으로 비교하도록 수정한 뒤 위 전체 시험을 통과했다. 최초 테스트 파일 경로 오기로 실행하지 못한 시도는 통과 근거에 포함하지 않는다. CLI --help로 명령 등록과 비밀번호 인수 부재 확인.
- 남은 단계: 사용자 직접 실행·비밀번호 숨김 입력. 성공 시 명령 자체가 백업 위치·해시 검증·보존 결과·학생 이전 세션 무효화를 출력한다. 이 문서의 자동 테스트 성공을 실제 비밀번호 재설정 완료로 표현하지 않는다. 사용자 실행 후 비밀번호나 해시 대신 출력된 백업 경로·성공/오류 문구만 공유하면 실제 DB 보존 범위를 다시 확인할 수 있다.

## 학생 4명 이름·학과 실제 데이터 변경 — 20261115

- 사용자 승인 범위: 기존 학생 4명의 `profiles.display_name`, `profiles.department` 총 8개 값만 변경. 앱 코드·seed-demo·참고본은 수정하지 않았다. 아래 이전 절의 “실제 DB 변경 없음”은 각 작업 당시 이력이다.
- 서버 종료 근거: 사용자가 실행 터미널의 서버 종료와 브라우저 새로고침 연결 실패를 확인해 전달했다. Windows 프로세스 직접 조회는 WSL `socket failed 1`로 실패했으며 도구로 확인했다고 주장하지 않는다.
- 변경 직전 SQLite backup API 백업: `student-profile-lab/instance/students.backup-profile-update-20261115-222848-557974.sqlite3`. 백업과 원본의 전체 스키마·전체 행 일치를 확인했다. 이전 대기 중 백업도 유지했다.
- 이메일별 users가 정확히 1개이고 DB 역할이 student인지, 연결된 profiles가 정확히 1개인지 재검증했다. `BEGIN EXCLUSIVE` 단일 트랜잭션 안에서 재검증하고 `UPDATE profiles SET display_name=?, department=? WHERE user_id=?` 파라미터 바인딩으로 각 1행을 변경했다. 누락·불일치·오류는 커밋 전에 전체 롤백하도록 실행했다.
- 커밋 전 전체 데이터·스키마 비교 후, 커밋 뒤 별도 읽기 전용 DB 연결로 네 이름·학과 및 전체 데이터·스키마를 재검증했다. 백업 대비 허용한 8개 값만 변경됐으며 계정 ID·이메일·비밀번호 해시·역할·auth_version·전화번호·과목·수강·성적 및 스키마는 보존됐다.
- 무결성 검사 `integrity_check`: ok. `foreign_key_check`: 위반 0. 테이블 행 수: courses 5, enrollments 12, profiles 5, users 5. DB 재생성·스키마 변경 없음.

| 이메일 | 저장된 이름 | 저장된 학과 |
| --- | --- | --- |
| student01@example.test | 김철수 | AI소프트웨어학부 |
| student02@example.test | 이영희 | 소프트웨어학부 |
| student03@example.test | 박민수 | 정보보호학과 |
| student04@example.test | 최길동 | 컴퓨터학부 |

- 이번 검증은 실제 데이터 변경 및 보존 검사이며 전체 앱 자동 시험과 브라우저 화면 확인은 재실행하지 않았다. 데이터 변경 관련 남은 문제 없음. 다음 확인은 필요 시 서버를 다시 시작해 화면에서 표시 확인이다.

## 작업 목록 및 진행 상황 (2026-11-15 확인)

아래 상태는 현재 앱 `student-profile-lab`의 코드와 테스트를 기준으로 한다.
상세 검증 기록: `student-profile-lab/VERIFICATION.md`.

- [x] STEP 1: 원본 코드·실제 DB 네 테이블 구조 확인. 이번 작업에서도 DB를 읽기 전용으로 대조했다.
- [x] STEP 2: 학생 본인 프로필·학기별 수강·성적 조회. 기존 구현과 테스트 9개를 재확인했다.
- [x] STEP 3: 공통 로그인·관리자 권한 확인 — pytest 전체 28개 통과, 완료.
  - 매 요청 DB 역할 확인, 비로그인 이동·권한 없는 사용자 403, 세션 위조·삭제 계정·역할 변경 차단을 확인했다.
  - 한글·이모지 CSRF 토큰에서 발생하던 500을 재현하고 400으로 거부하도록 수정했다.
  - 인증 테스트 3개 추가. 기존 테스트 포함 unittest 28개 통과(25.817초).
  - 사용자 환경 복구 후 기존 `.venv-wsl`에서 `.venv-wsl/bin/python -m pytest -q tests`를 직접 재실행했다. 실제 출력: `28 passed in 20.27s`(종료 코드 0).
  - DB 역할 확인, 인증·권한·CSRF·로그아웃·기존 기능 회귀 조건을 충족했다. 아래 DNS 실패 기록은 복구 전 이력이다.
- [x] STEP 4: 관리자 전체 학생 목록 및 학생별 프로필·수강·성적 상세 조회.
  - 관리자 홈 → `/admin/students` → `/admin/students/<student_id>` 연결. 전체 학생과 프로필·학기별 수강·성적을 조회한다.
  - DB 관리자 권한·대상 학생 검사, ID 범위 검사, 파라미터 바인딩, 프로필·수강 누락 안내, HTML 이스케이프 및 no-store 적용.
  - 추가 관리자 테스트 12개 통과. 전체 pytest 40개 및 unittest 40개 통과. 실제 DB 보존 확인.
- [x] STEP 5: 관리자 성적 수정(POST·CSRF·권한·대상 수강·성적 허용값·저장 결과 검증).
  - 학생 상세의 수강별 성적 선택·저장 폼, 전용 POST와 공통 CSRF·DB 관리자 검사 적용.
  - 대상 학생·소유 수강·ID 범위 확인, 허용값 검증, 저장 행 수·값 확인 및 오류 롤백 구현.
  - 신규 14개 통과. 전체 pytest 54개·unittest 54개 통과. 실제 DB 작업 전후 SHA256 동일.
- [x] STEP 6: 서버 보안·auth_version 적용·자동 시험과 정정된 사용자 수동 결과를 근거로 완료.
  - Windows unittest OK, 학생·관리자 로그인/조회/권한/로그아웃 성공, 뒤로 가기 개인정보 안 보임. 이전 재표시 보고는 잘못된 내용으로 철회됨. 추가 화면 스크립트의 실제 Chrome 복원 효과는 별도 미확인 제한이며 검증됐다고 주장하지 않는다.
- [x] STEP 7: README·기능/데이터구조·검증·진행 문서를 실제 구현과 정정된 현재 상태로 최종 정리 완료.
- 3주차 계획 범위 완료. 이후 주차의 확정 계획이나 새 기능 개발은 시작하지 않았다.

### 최신 사용자 보고 정정·완료 판정 (2026-11-15)

- 사용자 정정: 잘못 전달한 “로그아웃 후 뒤로 가기 → 개인정보 보임”을 “개인정보 안 보임”으로 바로잡았다. 나머지 Windows 전체 unittest OK·학생/관리자 로그인/조회/403/로그아웃 후 로그인 이동·새로고침 로그인 이동 결과는 유지된다. Windows 실행 건수·시간과 Chrome 버전은 미제공이다.
- 이는 과거 보고의 정정이며, 추가 화면 복원 코드가 문제를 해결했다는 결과나 최신 코드로 별도 bfcache 시험을 했다는 결과가 아니다. 잘못된 보고에 근거한 추가 변경을 하지 않는다.
- 기존 변경을 먼저 검토했다: base.html의 인증 화면 스크립트 로드, history-privacy.js의 pagehide 은닉·복원 GET, 관련 Python/Node 시험. 이번에 코드·테스트를 수정/제거하지 않았고 기존 변경을 임의로 되돌리지 않았다. 추가 스크립트의 실제 Chrome 복원 효과는 별도 미확인 제한으로 남긴다.
- 최신 자동 근거(2026-11-15 원본 WSL): pytest 76개(+하위 2개) 통과 51.58초, 최종 unittest 76개 통과 71.597초, Node 모의 이벤트 시험 4개 통과. 각 실패·건너뜀 0. 이번 문서 작업에서는 재실행하지 않았다. 원문 명령·환경·이력은 VERIFICATION.md 최신 절 참조.
- STEP 6은 서버 보안 시험·실제 인증 버전 적용 및 백업·보존 검증·정정된 사용자 수동 결과를 근거로 완료했다. 철회된 재표시 보고를 현재 미해결 결함으로 유지하지 않는다. 모든 브라우저·JavaScript 비활성·추가 화면 스크립트 효과까지 검증했다고 확대하지 않는다.
- STEP 7은 README.md·현재앱_기능과_데이터구조.md·VERIFICATION.md·NEXT_TASKS.md 네 문서의 상태와 설명을 실제 구현에 맞춰 최종 정리했다. 오래된 설명은 현재 판정과 구분해 이력으로 보존했다.
- 실제 DB·비밀번호·학사정보·스키마·가상환경·참고본은 변경하지 않았다. 이번 작업 중 실제 DB 파일 해시는 동일하다. **STEP 1~7 및 3주차 계획 범위 완료.** 아래 대기/미해결 기록은 정정 전 당시 판단이다.


### 이전: 정정 전 수동 보고·화면 보완·문서 정리 (2026-11-15)

아래 “개인정보가 보임” 보고는 사용자가 잘못된 전달이었다고 정정했다. 이 절은 변경 경위와 당시 시험 이력이며 현재 결함·미완료 판정이 아니다.

- 사용자 보고: Windows 전체 unittest OK(실행 건수·시간·명령 미제공), 학생 로그인·본인 조회 성공, 학생 관리자 접근 403, 학생 로그아웃 뒤 보호 주소 로그인 화면, 관리자 로그인·목록·상세 성공, 관리자 로그아웃 뒤 보호 주소 로그인 화면. 사용자 실행 결과이며 도구에서 다시 실행한 Windows 결과로 표시하지 않는다.
- 미해결 보고: 로그아웃 후 뒤로 가면 이전 개인정보가 보이고 새로고침하면 로그인 화면으로 이동한다. 후속 답변으로 Chrome임을 확인했고 정확한 버전은 미제공이다. 이 보고는 이번 보완 코드 적용 전이다.
- 서버 동적 응답의 Cache-Control: no-store 유지. 실제 DB 연결의 익명 Flask 요청은 /login 200·보호 주소 302, 모두 no-store였다. Pragma·Expires는 없었다. 임시 DB 실제 로그인에서 인증 화면 200·로그아웃 후 302 헤더와 데이터 미노출도 확인했다. 네트워크/Chrome에서 본 응답으로 표현하지 않는다.
- bfcache는 HTTP 캐시와 별개다. 증상은 브라우저 복원과 들어맞지만 Chrome Network·pageshow.persisted를 직접 확인하지 못해 원인은 미확정이다. 데스크톱/브라우저 도구·실행기 부재 및 socket PermissionError로 실제 브라우저 재현은 미실시다.
- 최소 수정: templates/base.html과 static/history-privacy.js. 로그인된 문서의 pagehide에서 화면을 가리고 pageshow.persisted이면 가린 상태로 새 GET을 요청해 기존 서버 인증을 다시 적용한다. 메뉴 숨김을 서버 인증 대책으로 삼지 않았고 인증·권한·CSRF·로그아웃 로직과 DB는 변경하지 않았다. JavaScript 비활성·차단 및 실제 Chrome의 시각 효과는 미검증이다.
- 회귀: tests/test_access.py에 헤더·스크립트·로그아웃 뒤 서버 차단 확인 추가. Node의 tests/test_history_privacy.cjs에서 이벤트 모의 4개 통과. 관련 Python 시험 39개(+하위 2개) 통과. 전체 pytest 76개(+하위 2개) 통과(51.58초), 최종 unittest 76개 통과(71.597초). 각 실패·건너뜀 0, 종료 0. unittest에서 발견한 정적 파일 응답 종료 경고는 테스트 응답을 명시적으로 닫아 수정했고 재실행에서 경고 없이 통과했다. 상세는 VERIFICATION.md의 최신 실행 표를 따른다.
- STEP 7 문서 작업을 이어 README.md·현재앱_기능과_데이터구조.md를 실제 기능·권한·라우트·컬럼·허용 성적·명령·로컬 제한에 맞춰 개편했다. 자동 계정 생성·고정 비밀번호·과거 미구현 안내를 제거했다. 검증 문서의 과거 이력은 유지하고 최신 판정을 앞에 배치했다.
- 사용자 재검증은 VERIFICATION.md의 “브라우저 재검증 순서”를 따른다. 패치 전 탭을 닫고 서버 재시작 후 새 보호 화면에서 스크립트·no-store 확인 → Preserve log 켜기/Disable cache 끄기 → 페이지 이벤트 boolean 관찰 → 로그아웃·뒤로·앞으로·새로고침의 화면과 새 GET 상태 구분. 정확한 Chrome 버전·상태·헤더·persisted 값만 전달하고 비밀번호·쿠키·개인정보는 보내지 않는다.
- **실제 DB·계정 비밀번호·학사정보 변경 없음. Chrome 재검증 전 뒤로 가기 항목·STEP 6·3주차 전체 완료는 보류한다. STEP 7 문서 개편은 수행했으나 검증 결과 반영·최종 완료 판정은 대기다.** 아래 미확인·대기 설명은 각 작업 당시의 이력이며 현재 판정은 이 항목을 따른다.

## 과거 작업 이력


### 최신 확인: 사용자 실행 후 관리자 비밀번호 변경 (2026-11-15)

- 실제 DB와 CLI 실행 직전 백업 `student-profile-lab/instance/students.backup-admin-password-20261115-181426-976347-cfeed91a.sqlite3`을 읽기 전용으로 비교했다. 대상 관리자 password_hash가 변경됐고 auth_version은 0 → 1로 증가했다. 해당 관리자의 이전 세션 버전은 현재 인증 검사에서 거부된다.
- 대상 두 컬럼 외 모든 계정·프로필·과목·수강·성적 및 스키마가 보존됐다. 무결성·외래키 검사 통과. 비밀번호 원문·해시·쿠키를 출력하거나 문서에 기록하지 않았다. 실제 DB는 이번 확인 중 변경하지 않았다.
- 실제 비밀번호 변경 확인 완료. 새 비밀번호로 실제 브라우저 로그인·조회·로그아웃 및 Windows 재검증 결과는 아직 확인하지 않았다. 전체 테스트를 다시 실행하지 않았다. 이전 “입력 대기·재설정 미실행” 문구는 사용자 실행 전 이력이다.

### 최신 별도 요청: 관리자 비밀번호 재설정 명령 준비 (2026-11-15)

- app.py에 `reset-admin-password` CLI를 추가했다. admin01@example.test 기존 관리자만 대상으로 TTY 숨김 입력·재입력 확인 → 백업 → Werkzeug 비밀번호 해시 저장·auth_version 증가 → 대상 두 컬럼 외 데이터 불변 확인 → 커밋 순서로 처리한다. 스키마 변경 없음. 해당 관리자 세션만 모두 무효화하며 다른 계정·학사정보를 유지한다.
- 비밀번호를 CLI 인수나 환경변수로 받지 않는다. 비TTY·숨김 입력 실패·빈 값·불일치를 거부하고, 백업·저장·결과 검증 실패는 롤백한다. 원문·해시·예외 상세를 출력·기록하지 않는다.
- 실제 DB 사전 백업: `student-profile-lab/instance/students.backup-admin-password-20261115-181029-049561-1596a263.sqlite3`. 전체 스키마·데이터 및 무결성을 확인했다. 실제 DB는 변경하지 않았고 실제 비밀번호 재설정은 사용자가 터미널에서 실행·입력할 때 수행된다. 실행 시 다시 최신 백업을 만든다.
- 수정: app.py, 신규 tests/test_admin_password.py, VERIFICATION.md, 루트 NEXT_TASKS.md. 신규 임시 DB 테스트 8개 통과(11.04초). 전체 pytest **75 passed, 2 subtests passed in 88.18s**, unittest **Ran 75 tests in 87.050s, OK**. 실패·건너뜀 0, 종료 0. 실제 DB·사전 백업의 전체 값 일치와 실제 DB 변경 없음을 최종 재확인했다.
- 사용자 명령(원본 앱 폴더의 본인 WSL 터미널): `.venv-wsl/bin/python -m flask --app app reset-admin-password`. 새 비밀번호는 본인 터미널에서 숨김 입력하고 채팅으로 보내지 않는다. 실행 중인 앱을 재시작할 필요는 없다.
- 실제 숨김 입력·실제 비밀번호 변경·브라우저 확인 및 Windows 재검증은 미확인이다. STEP 6 최종 완료·STEP 7 보류 상태를 임의 변경하지 않았다. 아래 과거의 “앱 코드 미수정” 설명은 해당 작업 당시 이력이다.

### 최신 선행 조건 점검: STEP 7 요청 (2026-11-15)

- STEP 1~5 완료, STEP 6 코드·실제 auth_version 적용·WSL 자동 검증 완료를 코드·템플릿·테스트·실제 DB·백업 기록으로 재확인했다. 기존 컬럼 값은 적용 전 백업과 일치하며 실제 DB는 읽기 전용으로만 확인했다.
- STEP 6에 남은 항목: 실제 서버·브라우저에서 기존 계정 로그인·조회·로그아웃 및 보호 페이지 재접근 확인, Windows에서 SQLite 연결 종료 수정 후 unittest 재검증. 최신 파일에는 해당 후속 결과가 없어 완료로 표시하지 않았다. 직전 /login 200은 Flask 테스트 클라이언트 결과다.
- 이번 요청의 “STEP 6 완료가 확인되면” 조건과 루트 AGENTS.md의 단계별 완료 후 진행 원칙에 따라 STEP 7 최종 문서 개편은 보류했다. 후속 확인 결과를 요청했으며 비밀번호·쿠키·개인정보는 요구하지 않았다.
- 인용한 결과: 2026-11-15 원본 WSL .venv-wsl의 직전 실제 적용 기록, pytest 67개(+하위 시험 2개)·unittest 67개 통과, 실패·건너뜀 0. 출처: VERIFICATION.md와 instance/auth-version-verification-20261115.json. 이번에는 전체 테스트를 다시 실행하지 않았다.
- 확인된 문서 정리 대상은 README의 자동 계정 생성·고정 로그인 안내·가상환경 재생성 예시, 두 안내 문서의 auth_version·마이그레이션 누락과 과거 미구현 설명이다. 해당 개편은 선행 조건 해소 후 수행한다.
- 이번 수정은 NEXT_TASKS.md·VERIFICATION.md의 현재 판정과 점검 이력뿐이다. 실제 DB·백업·앱 코드·테스트·가상환경·README·현재앱_기능과_데이터구조.md·참고본은 변경하지 않았다.
- **STEP 6 최종 완료 보류, STEP 7 최종 정리 보류, 3주차 전체 미완료.** 상세 단계별 근거와 남은 확인 방법은 VERIFICATION.md의 최신 요약·점검 기록을 따른다. 아래 기록은 당시의 진행 이력이다.

### 이번 작업의 제약 및 보존 확인

- 원본 Windows 연결 경로를 유지했다. Git 저장소가 없어 과거 변경 이력 비교는 불가하다. 앱 코드·기존 테스트·README·참고본은 이번에 수정하지 않았다.
- 실제 DB에는 승인된 users.auth_version 컬럼 1개만 추가했다. 기존 컬럼의 모든 값은 변경 전 기준·백업·적용 후 DB 사이에서 일치했다. DB 파일 해시는 스키마 변경으로 달라지는 것이 정상이며 데이터 보존 판정에 사용하지 않았다.
- 실제 HTTP 서버는 실행 환경의 소켓 권한 오류로 구동 불가했다. Flask 테스트 클라이언트의 실제 DB /login은 200이다. 네트워크·브라우저·기존 계정 로그인·조회·로그아웃 수동 확인과 Windows 재검증은 미완료다.

### 최신 STEP 6 실제 DB 적용 결과 (2026-11-15)

- 이번 사용자 요청으로 실제 users.auth_version 컬럼 추가·백업·검증을 명시적으로 승인받아 실행했다. 실제 DB: `student-profile-lab/instance/students.sqlite3`. 적용 전 users 컬럼은 id, email, password_hash, role이었다.
- WSL에서 확인 가능한 실행 중 앱 서버는 없어 기존 프로세스를 종료하지 않았다. 다른 프로세스도 종료하지 않았다. 포트 조회·접속은 권한 제한으로 실패하여 Windows 측 리스너 여부는 확인하지 못했다.
- 실행(앱 폴더): `.venv-wsl/bin/python -m flask --app app migrate-auth-version` → 종료 0, 컬럼 추가 성공. 재실행 → 종료 0, already present/no changes. DB 파일과 백업 목록이 추가로 변하지 않음을 확인했다.
- 백업: `student-profile-lab/instance/students.backup-auth-20261115-174708-248147.sqlite3`. 백업 무결성 및 변경 전 전체 스키마 일치를 확인했다. 검증 기준·결과 파일: `student-profile-lab/instance/auth-version-verification-20261115.json`(원본 개인정보·비밀번호 해시 값 없음).
- 기존 데이터 보존: users 5행, profiles 5행, courses 5행, enrollments 12행 유지. 각 테이블의 기존 컬럼 전체 값이 사전 기준·백업·적용 후와 일치했다. 계정·비밀번호 해시·역할·프로필·과목·수강·성적 보존. auth_version만 추가됐으며 사용자 5명 모두 초기값 0이다. 무결성·외래키 검사 통과.
- 전체 자동 시험은 임시 DB에서만 수행했다. `.venv-wsl/bin/python -m pytest -q tests` → **67 passed, 2 subtests passed in 58.65s**; `.venv-wsl/bin/python -m unittest discover -s tests -v` → **Ran 67 tests in 56.314s, OK**. 실패·건너뜀 0, 종료 0. 시험 종료 후 실제 DB·백업은 적용 직후와 같음을 확인했다.
- `.venv-wsl/bin/python app.py` → 소켓 생성 PermissionError(Operation not permitted), 종료 1. 추가 실제 DB 변경을 하지 않았다. 실제 DB를 연결한 Flask 테스트 클라이언트의 GET /login은 200, 로그인 form·CSRF·no-store가 존재하며 DB 변경 없음. 실제 브라우저 성공으로 표시하지 않는다.
- 사용자 수동 확인: 본인 WSL 터미널에서 원본 앱 폴더로 이동해 `.venv-wsl/bin/python app.py`, 브라우저 `http://127.0.0.1:5000/login`에서 기존 계정 정보를 직접 입력한다. 본인 또는 관리자 조회·로그아웃을 확인하되 성적 저장·seed-demo는 하지 않는다. 비밀번호를 채팅에 보내지 않는다. Windows 재시험은 원본 앱 폴더 PowerShell에서 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
- **실제 DB 적용·보존 검증 및 WSL 자동 검증 완료. 실제 서버·브라우저·기존 계정 수동 검증과 Windows 재검증은 미완료로 최종 완료 표시 보류. STEP 7 미착수.** 자세한 결과·환경 오류·재시도 안내는 VERIFICATION.md의 최신 실제 적용 기록 참고. 아래 미적용 기록은 이번 승인 이전의 이력이다.

### 이전 STEP 6 보완 결과 (2026-11-15, 실제 적용 승인 전)

- 학생·관리자 모두 실제 로그인 쿠키를 보관 → 정상 로그아웃 → 새 클라이언트에서 보호 페이지 200을 재현했다. 기존 session.clear()만으로는 보관 쿠키를 서버에서 취소하지 못했다. 추가 회귀 시험 2개를 포함한 수정 전 전체 pytest/unittest는 각각 통과 62·실패 2였다.
- 사용자가 `+yes`로 users.auth_version 컬럼 1개 추가 코드·임시 DB 검증을 승인했다. 실제 DB 변경은 승인 범위에서 제외했으며 실행하지 않았다. 새 테이블 없음. 기존 변경을 보존했다.
- 로그인 쿠키의 버전을 매 요청 DB와 비교하고 로그아웃 때 DB 버전을 커밋한 후 쿠키를 지운다. 해당 사용자의 모든 기존 세션을 무효화하며 다른 사용자는 유지한다. 재로그인 가능, 구 쿠키 재사용 불가. 기존 DB 역할 검사·공통 인증·권한·CSRF는 유지했다.
- 같은 키를 유지한 별도 Python 프로세스로도 구 쿠키 조회 302·성적 POST 400, 다른 사용자 200을 확인해 메모리나 키 교체에 의존하지 않음을 검증했다. 기존 앱의 실행마다 서명 키 난수 생성 동작은 별도로 유지되므로 실제 기본 설정 재시작은 모든 사용자의 재로그인도 요구한다.
- 명시적 `migrate-auth-version` CLI를 준비했다. 기존 DB 백업 후 컬럼 추가, 기존 행 보존·기본값 0·재실행 안전성을 임시 DB에서 검증했다. **실제 DB에는 실행하지 않았으며 컬럼이 없어 새 코드의 실제 앱은 503 안내 상태다.** 실제 적용은 별도 작업으로 남긴다. 요청 중 자동 스키마 변경은 없다.
- Windows 정리 오류가 난 별도 연결은 `contextlib.closing(sqlite3.connect(...))`으로 명시적으로 닫았다. sqlite 연결의 with는 커밋·롤백만 처리하며 연결 종료를 보장하지 않는다. 오류 무시 처리는 추가하지 않았다.
- 수정 파일: 앱의 app.py, tests/test_security.py, tests/test_access.py, tests/test_academic.py, tests/test_admin_students.py, tests/test_admin_grades.py, VERIFICATION.md 및 루트 NEXT_TASKS.md. README·참고본은 수정하지 않았다.
- 최종 명령(앱 폴더): `.venv-wsl/bin/python -m pytest -q tests` → **67 passed, 2 subtests passed in 66.77s**; `.venv-wsl/bin/python -m unittest discover -s tests -v` → **Ran 67 tests in 65.287s, OK**. 각 실패·건너뜀 0, 종료 코드 0. 세부 재현·중간 실패·관련 시험 결과는 VERIFICATION.md 참고.
- Windows `.venv/Scripts/python.exe --version`은 WSL UtilBindVsockAnyPort socket failed 1로 종료 1. Windows Python이 시작되지 않아 Windows 재검증은 미실행이다. PowerShell 재시도: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
- 실제 DB 작업 전후 SHA256: `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`, 동일. 실제 스키마·행·비밀번호 보존. 모든 공격 요청·마이그레이션 시험은 임시 DB만 사용했다.
- **STEP 6 코드 보완·WSL 검증 완료. 실제 DB 적용·Windows 재검증 미완료로 최종 완료 보류. STEP 7 미착수 유지.** 아래 이전 완료 기록은 당시 시험 범위의 이력이며 현재 판정은 이 항목을 따른다.

### 이전 완료 기록: STEP 6 (2026-11-15, 쿠키 재사용 미검증 당시)

- Windows C: 원본과 연결된 WSL 경로 및 지침을 확인하고, 실제 DB는 읽기 전용으로 테이블·컬럼·관계를 대조했다. STEP 1~5는 코드와 수정 전 54개 테스트 통과를 근거로 재확인했다. Git 저장소가 없어 과거 변경 이력 비교는 불가능하며 현재 파일을 보존하면서 필요한 부분만 수정했다.
- 기존 시험을 재사용하고 신규 요청 기반 보안 시험 8개를 추가했다. 학생의 URL·쿼리·폼 조작, 로그아웃한 현재 클라이언트의 조회·수정 차단, SQL 형태 입력, 성적 수정 대상 조작, 민감정보 응답·로그 비노출, 명시적 CLI 계정 준비를 확인했다.
- 재현·수정한 문제: 요청마다 고정 비밀번호의 기본 학생 계정이 다시 생성되던 동작 제거, SQLite 정수 범위를 넘는 세션 ID의 500 방지, DB 예외 상세 로그 노출 방지. 기존 공통 login_required·roles_required·CSRF·세션·본인 프로필·성적 수정 흐름은 유지했다.
- 계정 생성은 기존 `seed-demo` CLI에서 입력받은 비밀번호를 사용한다. 실제 DB의 기존 계정·비밀번호는 변경하지 않았다. 성적 빈 문자열은 STEP 5 기준의 미입력(NULL)으로 계속 허용하며, 필드 누락·공백·잘못된 형식·중복값은 거부한다.
- 수정: `student-profile-lab/app.py`, `tests/test_access.py`, `tests/test_database.py`, `VERIFICATION.md`, 루트 `NEXT_TASKS.md`. 추가: `student-profile-lab/tests/test_security.py`(테스트·VERIFICATION 경로는 앱 기준).
- 실행(앱 폴더): `.venv-wsl/bin/python -m pytest -q tests/test_security.py` → **8 passed in 10.89s**; `.venv-wsl/bin/python -m pytest -q tests` → **62 passed in 33.49s**; `.venv-wsl/bin/python -m unittest discover -s tests -v` → **Ran 62 tests in 32.896s, OK**. 각 실패·건너뜀 0, 종료 코드 0. 수정 전 실패 재현과 서버 재시작 후 재실행 이력은 VERIFICATION.md에 기록했다.
- 모든 테스트는 임시 DB를 사용했다. 실제 DB 작업 전후 SHA256은 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일하다. 실제 데이터·스키마·가상환경·참고본은 변경하지 않았다.
- 남은 제한: 자동 시험에서 Cache-Control: no-store를 확인했으나 실제 브라우저의 뒤로 가기·bfcache는 미검증이다. 로그아웃 시험은 현재 클라이언트 쿠키 상태 기준이며 이전 인증 쿠키를 별도 보관해 재사용하는 시험은 포함하지 않는다. 기존 README의 자동 계정 생성·데모 자격정보 안내 정리는 STEP 7에 남겼다. 이번에는 README를 수정하지 않았다.
- **STEP 6 완료, STEP 7 진행 가능·미착수.** 이번 검증에 필요한 두 기록 문서만 갱신했다. 아래 STEP 5 등의 미착수 설명은 당시의 이력이다.

### 최신 완료 기록: STEP 5 (2026-11-11)

- 현재 코드·실제 DB의 네 테이블과 관계를 읽기 전용으로 확인했다. 기존 성적은 A+/A0/B+/B0 및 NULL이며 DB 성적 허용값 제약은 없다.
- 허용값을 앱에 `A+`, `A0`, `B+`, `B0`, `C+`, `C0`, `D+`, `D0`, `F`로 정의했다. 미입력 선택의 빈 문자열은 NULL로 저장한다. 공백·대소문자 자동 보정 없이 누락·중복·목록 밖 값을 400으로 거부한다. 스키마 변경은 없다.
- 관리자 상세의 각 수강 행에 POST·CSRF 폼을 추가했다. 새 경로: `/admin/students/<student_id>/enrollments/<enrollment_id>/grade`.
- 기존 공통 CSRF·DB 관리자 검사를 사용한다. CSRF 오류는 400, 유효한 CSRF의 비로그인은 `/login` 이동, 학생은 403이다. 대상 학생 역할·수강 소유자·과목 연결·ID 범위가 잘못되면 404이다.
- 트랜잭션에서 대상 확인 후 해당 수강의 grade만 파라미터 바인딩으로 수정한다. 변경 건수와 저장값을 확인하고, 불일치 409·DB 오류 503은 롤백한다. 커밋 성공 후에만 성공 메시지와 303 상세 이동으로 결과를 알린다.
- 신규 테스트: `.venv-wsl/bin/python -m pytest -q tests/test_admin_grades.py` → `14 passed in 16.77s`.
- 전체 pytest: `.venv-wsl/bin/python -m pytest -q tests` → `54 passed in 42.54s`.
- 전체 unittest 회귀: `.venv-wsl/bin/python -m unittest discover -s tests -v` → `Ran 54 tests in 41.350s`, `OK`. 테스트 명령 모두 종료 코드 0.
- 테스트는 임시 DB만 사용했다. 정상·NULL·동일값 저장, 대상 행만 변경, 학생 조회 반영, 재수강 학기 분리, CSRF·권한·입력·대상 오류 거부, 저장 오류·결과 불일치 롤백을 확인했다. 기존 40개 회귀 테스트도 통과했다.
- 수정 파일: `student-profile-lab/app.py`, `templates/admin_student_detail.html`, `static/style.css`, `README.md`, `VERIFICATION.md`, 루트 `NEXT_TASKS.md`. 추가: `student-profile-lab/tests/test_admin_grades.py`(앱 내부 경로는 앱 기준).
- 실제 DB SHA256은 작업 전후 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일하다. 실제 데이터·스키마·가상환경·네트워크·참고본은 변경하지 않았다.
- 남은 제한: 수동 브라우저 검증은 수행하지 않았다. 화면과 저장 결과는 Flask 테스트 클라이언트로 확인했다. **STEP 6은 시작하지 않았으며 미완료 상태를 유지한다.** 다음 단계는 별도 요청에 따른 STEP 6 통합 보안 검증이다.

### 최신 완료 기록: STEP 3·4 (2026-11-11)

아래 DNS 실패·미완료 기록은 과거 이력이며 현재 상태는 위 체크리스트를 따른다.

- STEP 3: 사용자 보고 후 앱 폴더에서 `.venv-wsl/bin/python -m pytest -q tests` 재실행. 실제 출력 `28 passed in 20.27s`(종료 코드 0). 공통 인증·권한·기존 기능 회귀 조건을 확인하고 완료했다.
- STEP 4: 기존 네 테이블의 실제 정의를 읽기 전용으로 확인한 뒤 관리자 목록·상세 조회를 구현했다. 프로필이 없는 학생도 목록에 포함하며 상세에서는 계정과 수강을 확인할 수 있다. 학생이 아닌 대상·없는 ID·SQLite 범위를 넘는 ID는 404, 로그인한 학생의 관리자 경로 접근은 403이다.
- 새 테스트: `.venv-wsl/bin/python -m pytest -q tests/test_admin_students.py` → `12 passed in 13.04s`.
- 전체 테스트: `.venv-wsl/bin/python -m pytest -q tests` → `40 passed in 31.19s`.
- ID 범위 보강 후 대상 오류 테스트 재확인: `.venv-wsl/bin/python -m pytest -q tests/test_admin_students.py::AdminStudentTests::test_invalid_missing_and_admin_targets_return_404` → `1 passed in 2.30s`.
- 최종 코드 unittest 회귀: `.venv-wsl/bin/python -m unittest discover -s tests -v` → `Ran 40 tests in 30.050s`, `OK`. 모든 명령 종료 코드 0.
- 수정: `student-profile-lab/app.py`, `templates/admin.html`, `README.md`, `VERIFICATION.md`, 루트 `NEXT_TASKS.md`. 추가: `templates/admin_students.html`, `templates/admin_student_detail.html`, `tests/test_admin_students.py`(앱 기준 경로).
- 실제 DB의 작업 전후 SHA256은 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일하다. 모든 테스트는 임시 DB 사용. 스키마·실제 데이터·가상환경·네트워크 설정·참고본은 변경하지 않았다.
- 남은 제한: 브라우저 수동 화면 확인은 수행하지 않았다. Flask 테스트 클라이언트로 응답 HTML·링크·권한을 확인했다. Git 저장소는 없어 Git 상태 비교는 불가했다.
- 다음 작업: **STEP 5 관리자 성적 수정**. 이번에는 성적 수정 라우트·폼을 구현하지 않았다. 이후 STEP 6 통합 보안 검증, STEP 7 문서 최종 정리 순서로 진행한다.

### STEP 3 pytest 재검증 시도 (2026-11-11)

- 기존 `.venv-wsl` 확인: Python 3.14.4, Flask 3.1.3, Werkzeug 3.1.9, pip 25.1.1. pytest는 미설치다. 가상환경을 재생성하거나 기존 패키지를 업그레이드하지 않았다.
- `pypi.org`, `files.pythonhosted.org`의 DNS 조회가 모두 `[Errno -3] Temporary failure in name resolution`으로 실패했다. `https://pypi.org/simple/pytest/` 접속도 같은 이유로 실패했다.
- pip에 별도 인덱스·프록시 설정은 확인되지 않았으며 `PIP_NO_INDEX`도 설정되어 있지 않다. 작업 폴더 안에 pytest 패키지나 wheel 파일도 없다.
- 재시도 명령(앱 폴더): `.venv-wsl/bin/python -m pip install --disable-pip-version-check --no-cache-dir --retries 0 --timeout 10 -r requirements-dev.txt`.
- 결과: 종료 코드 1, pytest 배포본을 찾지 못했다는 메시지. DNS 실패가 별도로 확인되었으므로 pytest 버전 호환성 문제로 단정하지 않는다. pytest 전체 테스트는 **실행하지 못했다**.
- 대체 회귀 확인: `.venv-wsl/bin/python -m unittest discover -s tests -v` — **28개 통과, 18.042초**. 로그인·로그아웃·프로필·학생 학사정보·권한·CSRF·DB·백업 검증 포함. pytest 통과를 대신한 완료 처리는 하지 않는다.
- 해결 방법: Windows와 WSL에서 인터넷·DNS 및 실행 환경의 외부 연결 정책을 확인하고, 조직 네트워크에서 요구하는 승인된 프록시가 있다면 해당 설정을 확인한다. 시스템 DNS·프록시는 이번 작업에서 변경하지 않았다.
- 온라인 복구 후 앱 폴더에서 `.venv-wsl/bin/python -m pip install -r requirements-dev.txt`, `.venv-wsl/bin/python -m pytest -q` 순서로 실행한다.
- 오프라인 대안: 인터넷 연결 가능한 동일한 WSL/Python 환경에서 `python -m pip download -r requirements-dev.txt -d wheelhouse`로 의존성 전체를 내려받고, 원본 앱 아래 `wheelhouse/`로 전달한 후 `.venv-wsl/bin/python -m pip install --no-index --find-links=wheelhouse -r requirements-dev.txt`로 설치한다. Windows 전용 패키지 대신 대상 WSL/Python에 맞는 파일이 필요하다. 이번에는 다운로드·오프라인 설치를 수행하지 않았다.
- 상태: **STEP 3 미완료(환경 복구 후 pytest 검증 필요), STEP 4 미착수**. 실제 DB의 작업 전후 SHA256 동일 여부를 재확인했다. 앱 코드·실제 DB·참고본은 수정하지 않았다.

### STEP 3 최신 재확인 (2026-11-11, STEP 4 진행 금지 요청)

- `NEXT_TASKS.md`, `프로젝트_작업기준.md`를 다시 읽고 기존 `.venv-wsl`(Python 3.14.4)을 사용했다.
- 두 패키지 서버 `pypi.org`, `files.pythonhosted.org` 모두 DNS 조회에서 `gaierror(-3, 'Temporary failure in name resolution')` 발생. PyPI HTTPS 접속도 동일 원인의 `URLError`로 실패했다.
- DNS 실패가 확인되어 이번에는 패키지 설치를 재시도하지 않았다. `.venv-wsl/bin/python -m pytest -q`는 `No module named pytest`로 종료 코드 1. pytest 테스트는 실행되지 않았다.
- `.venv-wsl/bin/python -m unittest discover -s tests -v`: **28개 통과(18.764초)**. 인증·권한, 로그인·로그아웃·프로필, 학생 학사정보, DB·백업 회귀 검증 포함.
- 임시 DB 사용 코드를 재확인했으며 실제 DB의 작업 전후 SHA256은 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 같다.
- 앱 코드·실제 DB·가상환경·시스템 DNS/네트워크 설정은 변경하지 않았다. 문서 두 개만 갱신했다. **STEP 3 미완료, STEP 4 미착수**.

사용자가 직접 확인할 조치:

1. Windows PowerShell에서 `Resolve-DnsName pypi.org`, `Resolve-DnsName files.pythonhosted.org`를 실행한다.
2. 본인 WSL 터미널에서 `getent hosts pypi.org`, `getent hosts files.pythonhosted.org`, `curl -I --connect-timeout 10 --max-time 15 https://pypi.org/simple/pytest/`를 실행한다.
3. Windows에서도 실패하면 인터넷·VPN·조직 네트워크의 DNS/접속 제한을 담당자와 확인한다. Windows만 성공하면 WSL 연결 상태를 확인한다. 본인 WSL에서는 성공하고 에이전트만 실패하면 에이전트 실행 환경의 외부 네트워크 허용 여부를 확인한다. 현재 결과만으로 이 세 원인 중 하나를 확정할 수 없다.
4. 연결 복구 후 기존 앱 폴더에서 `.venv-wsl/bin/python -m pip install -r requirements-dev.txt`, `.venv-wsl/bin/python -m pytest -q`를 실행한다. 가상환경이나 DB 재생성은 필요하지 않다. 복구가 어렵다면 앞서 기록한 동일 WSL/Python 환경의 오프라인 wheel 설치 방법을 사용한다.

이 프로젝트는 기존 Flask 애플리케이션을 확장하는 작업이다.

작업 기준 경로: `C:\Users\hsy09\Downloads\[ASC]_agent`

## 절대 지켜야 할 사항

1. 기존 프로젝트를 새로 만들지 않는다.
2. 기존 로그인 및 세션 기능을 유지한다.
3. 기존 프로필 조회 기능을 유지한다.
4. 기존 데이터베이스 4개 테이블을 우선 재사용한다.
5. 임의로 DB를 삭제하거나 재생성하지 않는다.
6. 실제 DB 구조를 확인하지 않고 SQL을 작성하지 않는다.
7. 사용자 ID와 역할을 클라이언트 요청값만으로 판단하지 않는다.
8. 학생은 본인 데이터만 조회할 수 있어야 한다.
9. 관리자 기능은 서버 측 권한 검사를 적용한다.
10. 성적 수정은 관리자만 가능해야 한다.
11. SQL Injection과 CSRF를 방지한다.
12. 민감정보와 실제 개인정보를 GitHub에 올리지 않는다.

## 작업 진행 방식

한 번에 하나의 STEP만 진행한다.

각 단계는 다음 순서를 따른다.

1. 기존 코드 분석
2. 작업 계획 설명
3. 수정할 파일 목록 제시
4. 사용자에게 필요한 변경 사항 설명
5. 코드 구현
6. 테스트 실행
7. 결과 보고
8. 문서 갱신

테스트가 실패하면 다음 단계로 넘어가지 않는다.

## 보고 방식

각 단계 완료 후 다음을 보고한다.

- 완료한 기능
- 수정한 파일
- 코드 변경 내용
- 테스트 명령어
- 실제 테스트 결과
- 해결되지 않은 문제
- 다음 진행 단계

실제로 테스트하지 않은 기능은 완료했다고 기록하지 않는다.

사용자가 초보 개발자이므로 모든 설명은 한국어로 작성하고 코드의 역할과 이유를 설명한다.

## 작업 재개 요청 및 사전 확인

나는 Flask 기반 학사관리 시스템을 개발하고 있다.

첨부한 NEXT_TASKS.md와 프로젝트 인수인계 문서를 먼저 읽고 작업을 이어서 진행해 줘.

원본 프로젝트 경로:

`C:\Users\hsy09\Downloads\[ASC]_agent`

경로 표기는 앞서 실제 접근을 확인하고 사용자가 지정한 위 원본 경로를 기준으로 한다.

### 현재 목표

기존 로그인 및 프로필 조회 시스템을 유지하면서 학생과 관리자 역할을 구분하고 학사정보 조회 및 관리자 성적 수정 기능을 완성하는 것이다.

### 중요한 원칙

- 기존 프로젝트 구조 유지
- 기존 DB 4개 테이블 재사용
- DB 재생성 금지
- 기존 로그인 및 세션 기능 유지
- 학생은 본인 정보만 조회
- 관리자는 전체 학생 조회 및 성적 수정 가능
- 서버 측 권한 검사
- SQL 파라미터 바인딩
- CSRF 보호
- pytest를 통한 테스트

### 먼저 확인할 사항

1. 현재 작업 폴더에 접근할 수 있는가?
2. 프로젝트 파일을 읽고 수정할 권한이 있는가?
3. 기존 Git 상태는 어떠한가?
4. 실제 구현된 기능은 어디까지인가?
5. NEXT_TASKS.md에서 다음으로 진행할 작업은 무엇인가?

이전 문서의 완료 표시만 믿지 말고 실제 코드를 확인해 줘.

이후 아직 구현되지 않은 첫 번째 작업부터 하나씩 진행해 줘.

한 번에 모든 기능을 구현하지 말고, 각 단계의 테스트가 통과하면 다음 단계로 넘어가 줘.

설명은 모두 한국어로 작성해 줘.
