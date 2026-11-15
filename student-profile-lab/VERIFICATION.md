# 3주차 구현·검증 기록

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

현재 상태(2026-11-15, 사용자 보고 정정 반영): 로그아웃 후 뒤로 가기에서도 개인정보가 보이지 않음. Windows unittest OK와 나머지 학생·관리자 수동 결과는 유지된다. 코드·최신 자동 시험·실제 DB 적용·정정된 수동 결과를 근거로 STEP 6 완료, STEP 7 문서 최종 정리 완료, 3주차 계획 범위 완료. 추가 화면 복원 스크립트의 실제 Chrome 효과는 미확인 제한으로 별도 기록한다.

## 최신 사용자 보고 정정·STEP 6/7 최종 판정 — 2026-11-15

### 사용자 보고 정정

출처는 이번 대화에서 사용자가 직접 전달한 정정이다. 자동 시험이나 담당 도구의 브라우저 재현 결과로 바꾸어 기록하지 않는다.

| 항목 | 현재 유효한 사용자 보고 |
| --- | --- |
| Windows 전체 unittest | OK. 기존 보고 유지. 명령·건수·시간·상세 출력 미제공 |
| 학생 로그인·본인 정보 조회 | 성공 |
| 학생의 관리자 페이지 접근 | 403 |
| 학생 로그아웃 후 보호 페이지 접근 | 로그인 화면 |
| 관리자 로그인·학생 목록·상세 조회 | 성공 |
| 관리자 로그아웃 후 보호 페이지 접근 | 로그인 화면 |
| 로그아웃 후 뒤로 가기 | **개인정보 안 보임 — 사용자 정정** |
| 해당 화면 새로고침 | 로그인 화면으로 이동. 나머지 보고는 유지한다고 명시 |

잘못 전달된 원래 보고 “개인정보 보임”은 이력으로만 보존한다. 원인 미확정의 재표시 결함을 현재 결함으로 계속 관리하거나, 이미 추가한 스크립트 때문에 현상이 해결됐다고 기록하지 않는다. 사용자의 정정은 앞서 전달한 보고의 정정이며, 추가 스크립트가 반영된 최신 문서의 bfcache 복원을 별도로 재시험했다는 뜻으로 확대하지 않는다. Chrome이라는 기존 답변은 유지하며 정확한 버전·persisted·Network 관찰 결과는 미제공이다.

### 이미 추가된 변경 검토와 보존

- templates/base.html은 g.user가 있으면 static/history-privacy.js를 head에서 로드한다.
- history-privacy.js는 pagehide에서 문서를 가리고 pageshow.persisted 복원 때 가린 상태로 새 GET을 수행한다. 새 응답은 기존 서버 인증·현재 DB 역할·auth_version 검사로 처리된다.
- tests/test_access.py에는 로그인 화면 헤더·스크립트와 로그아웃 뒤 서버 차단 확인이 추가돼 있다. tests/test_history_privacy.cjs에는 Node 이벤트 모의 시험 4개가 있다.
- 위 코드·테스트는 자동 시험을 통과했고 이번 요청에서 수정·삭제·비활성화하지 않았다. 잘못된 보고만을 근거로 추가 수정을 하지 않았고 기존 변경을 임의로 되돌리지 않았다. 서버 인증·권한·CSRF·로그아웃 무효화 코드도 그대로 보존했다.
- 이 화면 보완은 서버 인증 대책을 대신하지 않는다. 실제 Chrome 복원 시 효과·순간 표시·JavaScript 비활성/차단의 화면 동작은 별도 미확인 제한이다. 스크립트 필요성·원인·실제 해결 효과가 입증됐다고 주장하지 않는다.

### STEP 6 완료 근거와 STEP 7 정리

| 단계 | 판정·근거 |
| --- | --- |
| STEP 1 | 완료. 원본·실제 테이블/관계 확인 |
| STEP 2 | 완료. 학생 본인 프로필·수강·학기·성적 구현과 자동 시험 |
| STEP 3 | 완료. 매 요청 DB 사용자·역할·버전, 공통 인증·권한·CSRF·로그인·로그아웃 시험 |
| STEP 4 | 완료. 관리자 학생 목록·상세와 학생 데이터 분리 시험 |
| STEP 5 | 완료. POST·CSRF·학생/수강 소유·성적·저장 결과 검증과 실패 롤백 시험 |
| STEP 6 | 완료. 최신 서버 보안 회귀, 실제 auth_version 적용·백업·기존 데이터 보존 기록, 정정된 사용자 Windows·기본 브라우저 수동 확인. 원래 재표시 문제 보고는 철회돼 추가 결함 해결 완료를 요구할 근거가 사라짐 |
| STEP 7 | 완료. README·기능/데이터구조·검증·진행 문서를 실제 코드 및 정정된 현재 상태에 맞춰 최종 정리 |
| 3주차 전체 | 위 계획 범위 완료. 모든 브라우저·운영 배포·추가 스크립트의 실제 복원 효과까지 검증됐다는 뜻은 아님 |

이번 수정 파일은 README.md, 현재앱_기능과_데이터구조.md, VERIFICATION.md, 루트 NEXT_TASKS.md 네 문서다. 이전 구현·시험·보존 이력을 유지하고 현행 판정과 구분했다. 실제 DB·계정·비밀번호·학사정보·스키마·가상환경·참고본은 변경하지 않았다. 마이그레이션·seed-demo·비밀번호 재설정·실제 로그인/로그아웃 요청을 실행하지 않았다.

### 인용한 시험과 이번 문서 검증

- 기존 최신 실행 출처: 이 문서의 정정 전 점검 실행 표(2026-11-15 원본 WSL .venv-wsl/Python 3.14.4, Node v24.21.0).
- `.venv-wsl/bin/python -m pytest -q tests`: **76 passed, 2 subtests passed in 51.58s**, 실패·건너뜀 0, 종료 0.
- `.venv-wsl/bin/python -m unittest discover -s tests -v`: **Ran 76 tests in 71.597s, OK**, 실패·건너뜀 0, 종료 0. 정적 파일 응답 종료 경고 보정 후 최종 실행이다.
- `node tests/test_history_privacy.cjs`: **4개 통과**, 실패·건너뜀 0, 종료 0. 모의 이벤트 시험이며 실제 bfcache 재현은 아니다.
- Windows OK는 사용자 보고다. WSL의 76개나 Node 4개를 사용자의 Windows 실행 건수로 기록하지 않는다.
- 이번에는 문서만 바꿨으므로 전체 테스트를 반복하지 않았다. app.py의 라우트·권한·ALLOWED_GRADES·인증 버전과 템플릿·화면 복원 스크립트·기존 테스트 및 실제 DB의 컬럼·관계를 대조했다. 문서 링크와 이전 오류 상태의 현재 표현도 확인한다.
- 읽기 전용 DB 확인: users 5·profiles 5·courses 5·enrollments 12행, users.auth_version 존재, integrity_check=ok, 외래키 위반 0. 이번 확인 전후 SHA256은 `b9ae2097495582e1ba45d69025fd79ed781f18574ec07e0931c5155e785bc047`로 같다. 파일 해시 동일은 이번 문서 작업 중 보존 확인이며 이전 스키마 변경 전 파일과 비교한 것이 아니다.

아래 브라우저 재검증 절차는 향후 추가 스크립트의 효과를 조사하려는 경우에만 참고한다. 철회된 잘못된 보고를 근거로 사용자에게 필수 재보고를 요구하거나 새 기능을 추가하지 않는다. 현재 확정된 이후 주차 계획은 없으며 새 개발을 시작하지 않았다.


## 이전: 정정 전 보고에 따른 점검·보완·문서 상태 — 2026-11-15

**정정 이력 안내:** 아래의 “개인정보가 보임” 보고는 사용자가 잘못 전달한 내용이라고 정정했다. 아래 미해결·완료 보류 판정은 당시의 이력이며 현재 판정이 아니다. 해당 현상을 실제로 재현했거나 보완으로 해결했다고 해석하지 않는다.

이 절은 과거의 Windows·기본 브라우저 미확인 기록보다 우선한다. 사용자 보고, 이번 자동 시험, 아직 확인하지 못한 원인을 구분한다.

| 단계 | 현재 상태 |
| --- | --- |
| STEP 1~5 | 구현·자동 시험 완료. 원본 분석, 학생 본인 조회, 공통 인증·권한, 관리자 조회·성적 수정 |
| STEP 6 | 서버 보안·실제 auth_version 적용 검증 완료. 사용자 Windows OK·기본 화면 성공 보고 접수. 뒤로 가기 개인정보 재표시의 수정 후 Chrome 재검증 대기 |
| STEP 7 | 이번 요청에 따라 README·기능/구조·검증·진행 문서 개편. 캐시 재검증 결과 반영과 최종 완료 판정은 대기 |
| 3주차 전체 | 미완료. 뒤로 가기 항목을 해결됐다고 기록하지 않음 |

### 사용자 수동 확인 결과

출처: 2026-11-15 사용자가 이번 대화에서 전달한 결과. 브라우저는 후속 메시지에서 **Chrome**이라고 확인했다. Chrome 버전·OS 버전·실행 명령·Windows 테스트 건수/시간·상세 출력은 전달받지 않았다. 아래 OK를 임의의 75개 또는 76개 통과로 바꾸지 않는다. 이 보고는 보완 코드 적용 **전** 결과다.

| 사용자 확인 항목 | 보고 결과 |
| --- | --- |
| Windows 전체 unittest | OK |
| 학생 로그인·본인 정보 조회 | 성공 |
| 학생의 관리자 페이지 접근 | 403 |
| 학생 로그아웃 후 보호 페이지 접근 | 로그인 화면 |
| 관리자 로그인·학생 목록·상세 조회 | 성공 |
| 관리자 로그아웃 후 보호 페이지 접근 | 로그인 화면 |
| 로그아웃 후 브라우저 뒤로 가기 | 이전 개인정보 화면이 보임 — 미해결 |
| 재표시 화면 새로고침 | 로그인 화면으로 이동 |

### 원인 점검과 확인의 한계

- app.py의 add_security_headers는 정적 파일 외 동적 응답에 Cache-Control: no-store를 넣는다. 인증된 학생·관리자 화면 200과 로그아웃 후 보호 요청 302의 실제 Flask 응답을 임시 DB 테스트로 확인했다. X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy: same-origin도 확인했다.
- 이번 실제 DB 연결의 익명 Flask 테스트 클라이언트 요청: GET /login 200, /me·/me/academic·/admin·/admin/students 모두 302 /login. 전부 Cache-Control: no-store였으며 Pragma·Expires 헤더는 없었다. 별도 HTTP 캐시 헤더를 추가하면 bfcache까지 차단된다고 가정하지 않고 기존 no-store를 유지했다. 이 검사는 네트워크·Chrome 응답 관찰이 아니다.
- HTTP 캐시는 응답을 재사용하고 bfcache는 페이지 전체 메모리를 복원한다. Chrome은 조건부로 no-store 페이지도 bfcache에 둘 수 있다. [Chrome no-store/bfcache 안내](https://developer.chrome.com/docs/web-platform/bfcache-ccns), [bfcache 수명주기·persisted 설명](https://web.dev/articles/bfcache).
- 사용자 증상은 브라우저 화면 복원과 들어맞지만 Network 요청 유무·복원 이벤트를 관찰하지 못해 **bfcache로 원인을 확정하지 않는다.** 서버가 뒤로 가기 요청에 200 개인정보를 새로 반환한 것인지도 그 브라우저에서 아직 관찰하지 않았다. 새로고침의 로그인 이동과 서버 자동 시험만으로 최초 뒤로 가기의 경로를 단정하지 않는다.
- cloud-desktop 지침을 확인했으나 연결된 desktop/browser 도구와 브라우저 실행 파일이 없다. Python Playwright·Selenium도 없고 socket.socket 생성은 PermissionError(errno 1)이다. 추가 설치·권한 우회·실제 사용자 비밀번호 요청을 하지 않았다. 실제 Chrome 재현은 미실시다.

### 최소 보완과 변경 파일

- templates/base.html: g.user가 있는 화면에 공통 history-privacy.js를 head에서 로드한다. 서버 권한 데코레이터·역할·CSRF·auth_version·로그아웃 로직은 수정하지 않았다.
- static/history-privacy.js: pagehide에서 문서를 가려 가능한 복원 스냅샷의 내용을 숨긴다. pageshow.persisted가 true이면 가린 상태에서 location.reload()로 새 GET을 수행해 서버의 현재 인증 상태로 다시 확인한다. 정상 새 응답에서는 표시 상태를 복구해 무한 새로고침을 피한다.
- 이 스크립트는 **화면 복원 노출 완화**이며 서버 인증이나 메뉴 숨김을 통한 권한 처리가 아니다. 실제 Chrome의 합성 화면·순간 재표시·JavaScript 차단/비활성 등의 효과는 이번 환경에서 확인하지 못했다. 해결·완전 차단을 주장하지 않는다. 이미 열린 패치 전 문서에는 새 스크립트가 소급 삽입되지 않는다.
- tests/test_access.py: 실제 로그인 요청으로 학생·관리자 화면의 헤더·스크립트 포함, 로그아웃 뒤 서버 302·데이터 미노출, 익명 로그인 화면의 스크립트 미포함, 정적 파일 제공을 검증했다. 데이터 수정 시험은 임시 DB에서만 수행했다.
- tests/test_history_privacy.cjs: Node vm으로 이벤트를 모의해 pagehide 은닉, 복원 시 가린 상태 새로고침, pagehide 없이 복원, 일반 새 응답에서 루프 없음 4건을 검증한다. 실제 DOM 렌더링·네트워크·bfcache 시험이 아니다.
- 문서: README.md와 현재앱_기능과_데이터구조.md를 현재 코드에 맞춰 개편했다. 자동 계정 생성·고정 비밀번호·과거 미구현 안내를 제거하고 기존 가상환경, 명시적 seed/migration/관리자 복구, 역할·라우트·컬럼·성적·버전·로컬 제한을 연결했다. NEXT_TASKS.md와 이 문서에는 사용자 보고와 미해결 항목을 분리했다. 과거 검증 이력은 보존했다.

### 이번 실행 결과

원본 WSL의 기존 .venv-wsl 및 설치돼 있던 Node v24.21.0을 사용했다. 가상환경·DB 스키마·패키지를 재설치하지 않았다.

| 명령·검사 | 실제 결과 |
| --- | --- |
| `.venv-wsl/bin/python -m pytest -q tests/test_access.py tests/test_security.py tests/test_admin_grades.py` | 39 passed, 2 subtests passed in 22.66s, 실패·건너뜀 0, 종료 0 |
| `node tests/test_history_privacy.cjs` | 4개 통과, 실패·건너뜀 0, 종료 0. 모의 이벤트 시험 |
| `node --test tests/test_history_privacy.cjs` | 러너 요약상 테스트 파일 1개 통과. 개별 4개 건수는 위 직접 실행으로 확인 |
| `.venv-wsl/bin/python -m pytest -q tests` | 76 passed, 2 subtests passed in 51.58s, 실패·건너뜀 0, 종료 0 |
| `.venv-wsl/bin/python -m unittest discover -s tests -v` | 최종 재실행 Ran 76 tests in 71.597s, OK. 실패·건너뜀 0, 종료 0. 정적 파일 응답 명시적 종료 후 경고 없음 |
| 실제 DB의 익명 Flask 응답 확인 | /login 200, 보호 주소 302 /login, no-store. 원본 파일 변경 없음 |
| Chrome 실제 bfcache·시각 효과 | 이 환경에서는 미실행. 사용자 재검증 필요 |

전체 unittest 첫 실행은 76개 통과(50.144초)였지만 새 정적 파일 테스트 응답에서 ResourceWarning이 있었다. 테스트 응답을 with 문으로 명시적으로 닫도록 수정했다. 해당 pytest `.venv-wsl/bin/python -m pytest -q tests/test_access.py -k history_guard` 재확인은 1 passed, 11 deselected in 7.14s(건너뜀·실패 0, 종료 0)였고 위 전체 unittest를 재실행해 경고 없이 통과했다. 이 테스트 자원 정리 외 실제 보완 코드는 전체 pytest 실행 이후 변경하지 않았다. Node 직접 실행은 4개 통과이며 실제 브라우저 시험이 아니다.

문서 검증은 app.py AST의 라우트·ALLOWED_GRADES와 실제 DB의 읽기 전용 PRAGMA 컬럼, 템플릿 폼·링크 및 CLI 코드를 대조했다. 두 안내 문서의 로컬 Markdown 파일 링크도 검사했다. 최초 자체 점검에서 안내 문서의 단계 상태 누락과 점검 스크립트의 URL 변환 문제를 발견해 문서 표현·점검식을 바로잡았으며, 최종 경로·허용 성적·컬럼·링크 점검은 통과했다. 코드 기능 시험 실패로 해석하지 않는다.

이번 Windows 보고는 사용자의 수정 전 전체 unittest OK이며, 이번 보완 코드의 Windows 실행 결과를 도구에서 새로 확보한 것은 아니다. 이전의 도구 내 Windows 실행 실패 이력은 당시 환경의 기록으로 유지한다.

### 브라우저 재검증 순서

1. Chrome 버전을 확인한다(메뉴 → 도움말 → Chrome 정보). 이 프로젝트 서버만 본인 터미널에서 Ctrl+C로 종료한 뒤 원본 앱 폴더에서 `.venv-wsl/bin/python app.py`로 한 번 다시 실행한다. Windows 환경을 사용했다면 기존 `.venv`의 Python으로 실행한다. 기존 키가 바뀌므로 학생·관리자 모두 재로그인해야 한다. 다른 프로세스는 종료하지 않는다.
2. 패치 전 탭을 닫고 새 탭을 연다. 로그인하고 보호 화면을 실제로 다시 방문해 새 base 템플릿과 `/static/history-privacy.js`가 로드됐는지 Sources/Network에서 확인한다. 앱 코드에 없는 오래된 페이지로 시험하지 않는다. **캐시 비활성화 옵션·강력 새로고침으로 문제를 가리지 않는다.** Network의 Preserve log를 켜고 Disable cache는 끈다.
3. 보호 페이지의 Document 응답이 200이며 Response Headers에 Cache-Control: no-store가 있는지 확인한다. 비밀번호·쿠키 값은 공유하지 않는다. 서버 시작 터미널의 접근 로그에서 같은 URL의 새 GET 시점·상태도 볼 수 있다.
4. 페이지에서 DevTools Console에 아래 진단 코드를 입력한다. 개인정보나 인증 정보를 출력하지 않고 두 이벤트의 boolean만 출력한다. 콘솔 Preserve log도 켠다. 새 문서로 이동하면 진단 리스너는 사라지므로 다른 시험 페이지에서 다시 등록한다.

```javascript
window.addEventListener('pagehide', e => console.log('privacy pagehide persisted:', e.persisted));
window.addEventListener('pageshow', e => console.log('privacy pageshow persisted:', e.persisted));
```

5. 화면의 로그아웃 버튼으로 POST /logout을 수행하고 302와 로그인 화면 이동을 확인한다. 브라우저 뒤로 가기를 누른다. **개인정보가 순간적으로라도 다시 보이는지** 관찰하고 Network에서 보호 URL의 새 Document GET이 있었는지 확인한다. 보완의 새로고침이 수행됐다면 보호 GET 302 → /login 200 흐름을 확인한다. 앞/뒤 이동과 새로고침을 반복하고 학생 프로필·학사정보, 관리자 목록·학생 상세에서 각각 시험한다.
6. 원인 구분: `pageshow.persisted=true`는 실제 bfcache 복원 근거다. pagehide.persisted=true만으로 복원됐다고 판정하지 않는다. 요청 없이 예전 화면이 보이거나 persisted=true 뒤 보완 GET이 있다면 서버의 새 개인정보 응답과 구분한다. 로그아웃 뒤 **새 보호 GET이 200 개인정보를 반환하면 서버 인증 문제로 취급**하고 URL·상태·시점을 보고한다. 캐시의 이전 200 항목과 새 요청을 혼동하지 않는다. persisted=false의 재표시는 HTTP 캐시·방문한 문서·실행 스크립트 등 추가 확인이 필요하다.
7. 보조 확인은 Chrome DevTools의 Application → Background services → Back/forward cache에서 가능하다. Test back/forward cache는 로그아웃 보안 검증 자체를 대신하지 않는다. [공식 도구 안내](https://developer.chrome.com/docs/devtools/application/back-forward-cache)
8. 결과는 Chrome 버전, 새 스크립트 로드 여부, 화면 재표시 여부, persisted 값, 새 GET의 URL·상태·no-store 유무만 전달한다. 원본 HAR·비밀번호·쿠키·학생 개인정보 화면은 보내지 않는다. JavaScript를 끄면 보완 스크립트가 동작하지 않으므로 이 한계는 서버 인증 실패와 구분한다. 필요하면 본인의 Windows 환경에서도 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`로 이번 코드 회귀 결과를 확인한다.

실제 DB·비밀번호·학사정보는 이번 작업에서 변경하지 않았다. 새 백업·seed-demo·마이그레이션·비밀번호 복구 명령도 실행하지 않았다. 이번 작업 시작·종료 실제 DB SHA256은 모두 `b9ae2097495582e1ba45d69025fd79ed781f18574ec07e0931c5155e785bc047`로 같아 이번 작업 중 보존을 확인했다. 이전 스키마 적용·비밀번호 변경 때의 해시와 같아야 한다는 뜻은 아니다. **Chrome 재검증 전에는 뒤로 가기 항목을 완료로 표시하지 않는다. STEP 7 안내 문서는 개편했지만 최종 상태 반영·STEP 6·3주차 전체 완료는 대기다.**

## 과거 검증 이력

아래 상태 표시는 당시의 판단이며 위 최신 절을 현재 상태로 사용한다.


## 이전 판정 요약 — 사용자 수동 보고 수신 전 (2026-11-15)

| 단계 | 현재 판정 | 근거 |
| --- | --- | --- |
| STEP 1 | 완료 | 원본 경로·현재 앱·DB 구조 대조 기록 및 이번 읽기 전용 재확인 |
| STEP 2 | 완료 | 세션 기반 본인 프로필·수강·학기·성적 구현, 학사정보 테스트 9개 |
| STEP 3 | 완료 | 공통 인증·매 요청 DB 역할 검사 구현, 인증 테스트 11개 |
| STEP 4 | 완료 | 관리자 목록·상세 구현, 관련 테스트 12개 |
| STEP 5 | 완료 | 관리자 성적 POST·CSRF·대상·입력·저장 검증, 관련 테스트 14개 |
| STEP 6 | 최종 완료 보류 | auth_version 실제 적용·데이터 보존·WSL 전체 테스트 통과. 실제 서버·브라우저·기존 계정 수동 확인과 Windows 정리 오류 재검증 결과 없음 |
| STEP 7 | 최종 정리 보류 | 이번 요청의 “STEP 6 완료가 확인되면” 조건이 아직 충족됐다고 확인할 수 없음 |

이하 단계별 완료·실패·미착수 표시는 당시 이력이다. 현재 상태는 이 표와 최신 기록을 우선한다. 아래 기존 테스트 통과 결과를 이번에 새로 실행한 결과로 해석하지 않는다.


- 실제 원본 폴더에 연결된 WSL Python 3.14와 Flask 3.1.3 사용.
- 실제 DB는 읽기 전용으로 sqlite_master의 테이블 정의를 확인했다. 네 테이블 및 외래키가 app.py와 일치한다.
- 참고본의 코드를 확인한 뒤 학생 전용 `/me/academic`, 프로필 링크, 표 스타일 및 테스트를 적용했다.
- 실행: `.venv-wsl/bin/python -m unittest discover -s tests -v`
- 결과: 학사정보 9개 + 기존 인증·DB 16개 = 총 25개 통과.
- 테스트는 임시 DB를 사용했다. 실제 DB를 재생성하거나 가상 데이터를 주입하지 않았다.
- 실제 DB의 작업 전 SHA256: `9B0C2A7997C872526A30B514435840DCE4C9511475E9A9BF5E9237E76B433A9C`.
- 수동 브라우저 화면 확인은 수행하지 않았다. 응답 HTML과 접근 제어는 Flask 테스트 클라이언트로 검증했다.
- 다음 단계: STEP 3 기존 공통 인증·역할 검사의 요구사항 충족 확인 후 STEP 4 관리자 학생 목록·상세 조회.

## STEP 3 검증 진행 — 2026-11-11

- 기존 코드와 실제 DB의 `sqlite_master` 테이블 정의를 읽기 전용으로 대조했다. 네 테이블·컬럼·외래키가 일치한다.
- `prepare_request()`는 세션의 정수 사용자 ID로 DB 계정을 다시 읽는다. `roles_required()`는 현재 DB 역할로 접근을 검사한다.
- 기존 인증 테스트가 비로그인 리다이렉트, 학생의 관리자 접근 403, 역할 위조, DB 역할 변경, 삭제 계정, 잘못된 ID, 역할별 로그인, CSRF·로그아웃 및 캐시 방지를 검증한다.
- 수정 전 전체 실행: `.venv-wsl/bin/python -m unittest discover -s tests -v` — 25개 통과(20.990초).
- 인증 테스트 3개 추가: 잘못된 CSRF 토큰, 잘못된 비밀번호·SQL 삽입 형태의 이메일, 로그인 시 이전 세션과 CSRF 토큰 제거.
- 오류 재현: `.venv-wsl/bin/python -m unittest discover -s tests -p test_access.py -v` — 11개 중 1개 실패. 비ASCII CSRF 문자열 비교에서 `TypeError`로 500 발생.
- 수정: `hmac.compare_digest()`에 UTF-8 바이트를 전달한다. 잘못된 토큰을 400으로 거부하며 기존 로그인 상태를 유지한다.
- 수정 후 전체 실행: `.venv-wsl/bin/python -m unittest discover -s tests -v` — 28개 통과(25.817초). 기존 로그인·프로필·학사정보·DB·백업 회귀 테스트 포함.
- pytest는 가상환경과 시스템 Python에 없다. `.venv-wsl/bin/python -m pip install pytest`는 패키지 서버 DNS 해석 실패로 종료 코드 1. pytest 테스트는 실행하지 못했다.
- 재현 가능한 개발 의존성을 `requirements-dev.txt`에 기록했다. 네트워크 복구 후 설치하고 `.venv-wsl/bin/python -m pytest -q`를 실행해야 한다.
- STEP 3은 pytest 검증 대기 상태로 유지한다. 다음 STEP의 코드는 수정하지 않았다.
- 실제 DB SHA256은 작업 전후 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일하다. 테스트는 임시 DB만 사용했다.
- 원본 폴더와 앱에 Git 저장소가 없어 Git 상태 비교는 불가능했다. 브라우저 수동 검증은 수행하지 않았다.

## STEP 3 pytest 재시도 — 2026-11-11

- 기존 `.venv-wsl`의 Python 3.14.4, Flask 3.1.3, Werkzeug 3.1.9, pip 25.1.1을 확인했다. `.venv-wsl/bin/python -m pytest --version`은 `No module named pytest`로 실패했다.
- `socket.getaddrinfo()`로 `pypi.org`, `files.pythonhosted.org`를 확인한 결과 모두 `[Errno -3] Temporary failure in name resolution`이었다. `urllib.request.urlopen()`으로 PyPI HTTPS 접속도 같은 오류를 확인했다.
- pip 인덱스·프록시의 별도 설정과 `PIP_NO_INDEX` 설정은 확인되지 않았다. 작업 폴더 내 pytest 패키지·wheel 파일도 찾지 못했다.
- 앱 폴더에서 실행: `.venv-wsl/bin/python -m pip install --disable-pip-version-check --no-cache-dir --retries 0 --timeout 10 -r requirements-dev.txt`.
- 설치 결과: 종료 코드 1. Flask는 이미 설치되어 있으며 pytest는 배포본을 찾지 못했다는 오류로 설치되지 않았다. DNS 실패가 확인된 상황이므로 이 메시지만으로 Python/pytest 버전 비호환을 판단할 수 없다.
- 기존 기능 회귀 실행: `.venv-wsl/bin/python -m unittest discover -s tests -v` — **28개 통과(18.042초)**. 인증 11개, 학생 학사정보 9개, DB·기존 기능 8개를 확인했다. pytest는 실행하지 못했으며 STEP 3은 미완료로 유지한다.
- 환경 복구 방법과 동일 WSL/Python 환경을 이용한 오프라인 wheel 설치 절차는 루트 `NEXT_TASKS.md`에 기록했다. DNS·프록시 설정이나 가상환경을 재생성·변경하지 않았다.
- 실제 DB의 작업 전후 SHA256: `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`. 테스트는 임시 DB만 사용했다.
- 이번 변경 파일은 `NEXT_TASKS.md`, `VERIFICATION.md`뿐이다. STEP 4 관리자 목록·상세 조회는 시작하지 않았다.

## STEP 3 최신 재확인 — 2026-11-11 (STEP 4 진행 금지 요청)

- 요청된 두 기준 문서를 다시 읽고 기존 `.venv-wsl`의 Python 3.14.4 및 pytest 미설치 상태를 확인했다.
- `pypi.org`, `files.pythonhosted.org` DNS 조회: 모두 `gaierror(-3, 'Temporary failure in name resolution')`. PyPI HTTPS 확인: 동일 DNS 오류의 `URLError`.
- DNS가 계속 실패해 패키지 설치는 재시도하지 않았다. `.venv-wsl/bin/python -m pytest -q`는 종료 코드 1, `No module named pytest`. pytest 테스트는 실행하지 못했다.
- `.venv-wsl/bin/python -m unittest discover -s tests -v`: **28개 통과(18.764초), 종료 코드 0**. 기존 기능과 인증·권한·CSRF·DB 보존·백업 회귀 검증을 포함한다.
- 테스트 세 파일의 임시 DB 전환·복구 코드를 확인했다. 실제 `instance/students.sqlite3`의 작업 전후 SHA256은 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 같았다.
- 시스템 네트워크 설정, 가상환경, 앱 코드, 실제 DB는 변경하지 않았다. **STEP 3 미완료, STEP 4 미착수**를 유지한다.
- 사용자 직접 조치: Windows의 `Resolve-DnsName`, WSL의 `getent hosts` 및 `curl`로 동일 서버 접속을 비교한다. Windows/WSL/에이전트 환경 중 어디에서 실패하는지에 따라 인터넷·VPN·조직 DNS·실행 환경 네트워크 정책을 확인한다. 구체적인 명령과 복구 후 설치·검증 순서는 루트 `NEXT_TASKS.md`의 최신 재확인 항목에 기록했다.

## STEP 3 완료 확인 — 2026-11-11

- 사용자의 pytest 통과 보고 후 기존 앱·가상환경에서 `.venv-wsl/bin/python -m pytest -q tests`를 직접 실행했다.
- 실제 출력: `28 passed in 20.27s`(종료 코드 0). 인증 11개, 학생 학사정보 9개, DB·기존 기능 8개 모두 통과했다.
- 매 요청 DB 역할 확인, 비로그인 리다이렉트·비허용 역할 403, 역할·ID 위조 및 삭제 계정 차단, CSRF·세션 초기화·로그아웃·캐시 방지와 기존 로그인·프로필·학사정보 회귀 검증을 확인했다. STEP 3 완료 조건을 충족해 완료 처리했다.
- 실제 DB를 읽기 전용으로 대조했으며 SHA256은 기존 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`와 같다. 기존 가상환경을 재생성하거나 패키지를 재설치하지 않았다.
- 다음 단계는 STEP 4 관리자 학생 목록·상세 조회이며 STEP 5 성적 수정은 아직 범위에 포함하지 않는다.

## STEP 4 완료 — 2026-11-11

- 실제 DB의 네 테이블 정의와 기존 코드·템플릿·테스트를 확인한 뒤 기존 구조 안에서 조회 기능만 추가했다.
- `/admin/students`: `users.role = 'student'`인 전체 학생을 ID 순서로 표시. `LEFT JOIN profiles`로 프로필 없는 학생도 포함한다. 목록에서 이름·이메일·학과와 상세 링크를 제공한다.
- `/admin/students/<int:student_id>`: 현재 요청자의 DB 관리자 역할과 대상의 DB 학생 역할을 확인한다. SQLite 정수 범위를 벗어나는 ID·없는 학생·관리자 대상은 404. 프로필·학기 내림차순 수강·성적을 표시하며 NULL은 미입력으로 안내한다.
- 두 경로는 `roles_required("admin")`, SQL 바인딩, Jinja 자동 이스케이프, 공통 no-store 헤더를 사용한다. 비로그인은 로그인으로 이동, 학생은 403. POST는 허용하지 않는다.
- 수정: `app.py`, `templates/admin.html`, `README.md`, `VERIFICATION.md`, 루트 `NEXT_TASKS.md`. 추가: `templates/admin_students.html`, `templates/admin_student_detail.html`, `tests/test_admin_students.py`.
- 새 관리자 테스트: `.venv-wsl/bin/python -m pytest -q tests/test_admin_students.py` → `12 passed in 13.04s`.
- 전체: `.venv-wsl/bin/python -m pytest -q tests` → `40 passed in 31.19s`.
- 추가 ID 범위 보강 검증: `.venv-wsl/bin/python -m pytest -q tests/test_admin_students.py::AdminStudentTests::test_invalid_missing_and_admin_targets_return_404` → `1 passed in 2.30s`.
- 최종 코드의 전체 unittest: `.venv-wsl/bin/python -m unittest discover -s tests -v` → `Ran 40 tests in 30.050s`, `OK`. 위 명령 모두 종료 코드 0.
- 테스트 범위: 전체 학생 목록과 이동 링크, 학생별 데이터 분리·학기 순서·재수강·미입력 성적, 비로그인·역할 위조·권한 변경·계정 삭제, 없는 대상·관리자 대상·ID 범위, 빈 목록·프로필·수강, HTML 이스케이프, 비밀번호 해시 비노출, POST 차단, 로그아웃, 임시 DB 전체 덤프 보존. 기존 인증·프로필·학사정보·DB·백업 회귀 테스트도 통과했다.
- 실제 DB의 작업 전후 SHA256: `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일. 스키마와 실제 데이터를 변경하거나 재생성하지 않았다. 가상환경·패키지·네트워크 설정도 변경하지 않았다.
- 브라우저 수동 검증은 미실시. HTML·링크·권한은 Flask 테스트 클라이언트로 확인했다. Git 저장소가 없어 Git 변경 이력 비교는 불가했다.
- STEP 4 완료. 다음은 STEP 5 관리자 성적 수정이며 해당 기능은 아직 구현하지 않았다.

## STEP 5 완료 — 2026-11-11

- 요청 범위: 관리자 성적 수정만 구현하고 해당 기능 검증 및 기존 기능 회귀 테스트를 수행했다. STEP 6 통합 보안 검증은 시작하지 않았다.
- 두 기준 문서·기존 코드와 실제 DB 네 테이블의 정의·관계를 읽기 전용으로 확인했다. 기존 grade는 TEXT·NULL 허용이며 허용값 제약이 없어 앱의 입력 목록으로 검증한다. 테이블·컬럼 변경이나 추가 없이 기존 enrollments.grade를 사용한다.
- 허용값: A+, A0, B+, B0, C+, C0, D+, D0, F 및 미입력(NULL). 기존 A+/A0 표기에 맞춘 규칙이다. 빈 문자열만 NULL로 변환하며 공백·대소문자는 자동 보정하지 않는다. 누락·중복·허용 목록 밖 값은 400으로 거부한다.
- 학생 상세에 수강별 선택·저장 폼과 CSRF 토큰 추가. 알 수 없는 기존 성적은 표시하되 허용값을 다시 선택하도록 한다. 정상 저장 후 현재 값과 1회 성공 메시지를 표시한다.
- POST 경로: `/admin/students/<student_id>/enrollments/<enrollment_id>/grade`. 기존 prepare_request의 CSRF와 roles_required("admin")을 재사용한다. 잘못된 CSRF는 400이며, 유효한 CSRF일 때 비로그인은 로그인 이동·학생은 403이다. DB 역할 변경과 삭제 계정도 다음 요청에 반영된다.
- 학생·수강 ID의 SQLite 정수 범위, 대상 DB 학생 역할, 해당 학생의 수강 및 과목 연결을 확인한다. 대상 오류는 404. 폼의 role·user_id는 권한·대상 판단에 사용하지 않는다.
- BEGIN IMMEDIATE 트랜잭션에서 해당 행 grade만 바인딩 UPDATE. 변경 건수 1 및 다시 읽은 grade를 확인한다. 불일치 409, DB 예외 503에서 롤백한다. 커밋이 끝난 후에만 성공 메시지를 남기고 303으로 상세 화면에 이동한다.
- 수정: `app.py`, `templates/admin_student_detail.html`, `static/style.css`, `README.md`, `VERIFICATION.md`, 루트 `NEXT_TASKS.md`. 추가: `tests/test_admin_grades.py`.
- 신규 pytest: `.venv-wsl/bin/python -m pytest -q tests/test_admin_grades.py` → `14 passed in 16.77s`.
- 전체 pytest: `.venv-wsl/bin/python -m pytest -q tests` → `54 passed in 42.54s`.
- 전체 unittest: `.venv-wsl/bin/python -m unittest discover -s tests -v` → `Ran 54 tests in 41.350s`, `OK`. 모두 종료 코드 0.
- 검증: 폼·CSRF·현재 선택값, 허용 등급·NULL·동일값 저장, 별도 DB 연결로 커밋 확인, 대상 grade 이외의 네 테이블 데이터 보존, 학생 본인 화면 반영, 입력·권한·CSRF·대상 검증, 다른 학생 수강 및 재수강 학기 분리, GET 차단. 임시 DB 트리거로 저장 실패·저장값 불일치를 재현해 롤백과 성공 메시지 미표시를 확인했다. 기존 40개 회귀 테스트도 통과했다.
- 모든 테스트는 임시 DB를 사용했다. 실제 DB의 작업 전후 SHA256은 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 같다. 실제 DB·스키마·가상환경·참고본은 변경하지 않았다.
- 수동 브라우저 검증은 미실시. Flask 테스트 클라이언트로 화면 HTML·저장 결과·접근 제어를 확인했다. 다음 STEP 6은 미착수 상태로 유지한다.


## STEP 6 인증·권한·데이터 접근 보안 검증 — 2026-11-15

### 원본·선행 단계·테스트 격리 확인

- 작업 위치는 `/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab`이다. `pwd`, `findmnt -T student-profile-lab`로 Windows C: 원본의 drvfs/9p 연결을 확인했다. 다른 위치에 프로젝트를 복사하지 않았다.
- 루트 `AGENTS.md`, `프로젝트_작업기준.md`, `NEXT_TASKS.md`와 이 검증 문서를 읽었다. 앱 아래 추가 AGENTS.md는 없다. 참고본 `references/student-profile-lab-week3` 및 별도 `student-profile-lab-week3` 사본은 작업 대상에서 제외했다.
- 루트와 앱 모두 Git 저장소가 아니므로 기존 미커밋 변경 여부는 판별할 수 없다. 시작 시 앱 소스·문서·DB 파일의 SHA256 목록을 확보해 이번 수정 범위를 비교했다. 기존 내용을 되돌리지 않았고 README·템플릿·스타일·참고본을 수정하지 않았다. 비교용 임시 목록은 확인 후 삭제한다.
- 실제 DB는 URI `mode=ro`로 연결해 sqlite_master와 foreign_key_list를 확인했다. 실제 DB에 앱 요청이나 CLI를 실행하지 않았다.
- 확인한 컬럼: users(id, email, password_hash, role), profiles(user_id, display_name, department, phone), courses(id, code, title, credits), enrollments(id, user_id, course_id, semester, grade). profiles.user_id 및 enrollments.user_id → users.id(CASCADE), enrollments.course_id → courses.id(RESTRICT). 수강의 학생·과목·학기 조합은 UNIQUE이며 grade는 NULL 허용 TEXT이다. 네 테이블 구조 변경 없음.
- STEP 1은 위 구조 대조로 확인했다. STEP 2의 세션 기반 프로필·학기별 수강 조회, STEP 3의 공통 인증·DB 역할 검사, STEP 4의 관리자 목록·상세, STEP 5의 POST 성적 수정 코드를 직접 확인했다. 수정 전 기존 테스트 전체 54개 통과로 선행 단계 기능을 재확인했으며, 이번에 발견한 보안 예외는 아래와 같이 보강했다.
- 모든 기존 테스트의 setUp에서 DATABASE를 임시 경로로 교체한 다음 DB 초기화·클라이언트 요청을 수행하고 tearDown에서 복구함을 먼저 확인했다. 새 보안 테스트는 연결 전에 실제 DB 경로와 다름을 assert한다. DB/스키마 삭제·트리거 생성·역할 변경·계정 삭제·백업 시험은 모두 임시 DB 내부에서만 수행했다. 기존 학사정보 테스트는 시스템 임시 디렉터리를, 나머지는 앱 아래 임시 디렉터리를 사용하며 종료 시 정리한다.
- 기존 `.venv-wsl` 사용: Python 3.14.4, Flask 3.1.3, Werkzeug 3.1.9, pytest 9.2.0. 패키지 설치·가상환경 재생성·네트워크 설정 변경 없음. 기존 실행 방식은 `python app.py` 또는 `.venv-wsl/bin/python app.py`이며 실제 DB 보존을 위해 이번 검증에서는 서버를 구동하지 않았다.

### 발견한 문제와 최소 수정

1. 요청 초기화가 고정 비밀번호의 기본 학생을 자동 생성했다. 기본 학생 삭제 후 다음 요청에서 계정이 다시 만들어져 삭제 세션의 신원 검사에 영향을 주었다. `initialize_database()`에서 데모 계정·프로필 자동 삽입을 제거했다. 웹 요청은 기존 스키마 준비만 수행하며, 계정 생성은 기존 `seed-demo` CLI가 숨김 입력 또는 환경변수로 받은 비밀번호로 처리한다. 기존 DB 계정·비밀번호는 변경하지 않았다.
2. 정수형 세션 user_id가 SQLite signed 64-bit 범위를 넘으면 500 OverflowError가 발생했다. DB 조회 전에 `type(user_id) is int`와 `1 <= user_id <= 2**63 - 1`을 함께 검사한다. 잘못된 세션은 제거하고 `/login`으로 이동한다.
3. 성적 수정 실패 시 `logger.exception`이 DB 예외 상세를 로그에 남겼다. 임시 트리거가 민감 문자열을 예외에 넣는 상황에서 재현했다. 고정 `logger.error` 메시지로 바꿔 상세 문자열 노출을 막았다. 응답은 기존 일반 안내 503, 데이터는 롤백한다.

수정 파일: `app.py`, `tests/test_access.py`, `tests/test_database.py`, 루트 `NEXT_TASKS.md`, 이 문서. 추가 파일: `tests/test_security.py`(8개). 기존 테스트 2개는 기본 학생을 명시적 임시 fixture로 만들도록 바꾸고 로그인 회귀 시험에 임시 비밀번호를 사용한다. 새 보안 테스트는 기존 테스트가 이미 다루는 허용 성적·소유권·CSRF 조합을 중복 작성하지 않고 추가 공격 입력과 위 오류를 검증한다.

### 실제 요청 검증 범위와 근거

| 항목 | 자동 테스트와 결과 |
| --- | --- |
| 비로그인 보호 페이지 | test_access, test_academic, test_admin_students: /me, /me/academic, /admin, 관리자 목록·상세에서 302 /login. 성적 POST는 유효 CSRF의 비로그인 요청에서 302. |
| 로그인·세션 초기화·로그아웃 | test_access 및 test_security: 실제 로그인 POST에서 DB 역할로 이동, 이전 세션·CSRF 제거. 학생·관리자 모두 로그아웃한 현재 클라이언트로 모든 조회 경로 접근 차단. 이전 CSRF의 성적 POST는 400, 새 익명 CSRF를 얻어도 성적 POST는 302이며 DB 보존. |
| 캐시 노출 방지 헤더 | 보호 조회 200, 로그인 이동 302, 성적 수정 303, 400/403/404/405 등의 응답에서 Cache-Control: no-store 확인. 실제 브라우저 뒤로 가기·메모리 캐시·bfcache는 미검증이다. |
| 학생 본인 정보 | test_academic, test_access: 본인 프로필·수강·학기·성적 조회 및 다른 학생 고유 과목 미노출. test_security: URL ID 추가 404, 쿼리·GET 폼 body의 타인 ID 무시, 유효 CSRF의 조회 POST 405. |
| 학생의 관리자 접근 | test_admin_students/test_admin_grades: 관리자 목록·상세 및 성적 POST에서 403. 세션·쿼리·폼의 role=admin 및 타인 user_id로 우회 불가. |
| 관리자 조회 | test_admin_students: 전체 학생 목록, 학생별 프로필·학기별 수강·성적, 미등록 프로필 및 미입력 성적, 데이터 분리·HTML 이스케이프 확인. |
| 성적 수정 방법·CSRF | test_admin_grades: GET 405 및 DB 불변, 누락·변조·한글·이모지 CSRF 400 및 DB 불변. 정상 CSRF+관리자 POST는 303, 상세의 결과와 별도 DB 연결의 저장값 확인. |
| 학생·수강 대상 검증 | test_admin_grades: 없는 학생·관리자 대상·없는 수강·타인 수강 조합·삭제 대상·대상 역할 변경·정수 범위 오류 404, 실패 시 전체 DB dump 동일. |
| 성적 입력 | 실제 ALLOWED_GRADES 및 STEP 5 기준: A+, A0, B+, B0, C+, C0, D+, D0, F. 빈 문자열은 허용된 미입력(NULL)이며 성공한다. grade 필드 누락·중복·공백·목록 밖·숫자·잘못된 형식·SQL 문자열은 400. 빈 문자열을 무조건 거부하면 기존 STEP 5 규칙과 충돌하므로 기존 규칙을 유지한다. |
| 변경 범위·롤백 | test_admin_grades: 대상 수강 grade 외 네 테이블 보존, 재수강 다른 학기 보존, 학생 본인 화면 반영. DB 쓰기 오류 503·저장값 불일치 409에서 롤백. test_security: 폼·쿼리의 타인 ID·성적이 URL 대상과 폼 grade를 덮어쓸 수 없음. |
| 매 요청 현재 DB 역할 | prepare_request는 세션 정수 ID로 DB의 id/email/role을 매번 읽고 공통 데코레이터가 g.user로 판단한다. test_access/test_academic/test_admin_students/test_admin_grades에서 로그인 상태의 역할 변경·사용자 삭제를 다음 요청에 반영한다. test_security는 기본 학생 삭제도 계정 재생성 없이 차단함을 검증한다. |
| SQL 입력 | app.py 13곳·seed_data.py 8곳의 execute/executemany/executescript 첫 인자는 모두 고정 문자열임을 AST 및 코드로 확인했다. 입력은 ? 바인딩이며 스키마 DDL은 입력을 받지 않는다. 기존 이메일·성적·상세 ID 공격 시험에 더해 test_security에서 비밀번호·학생 쿼리 ID·성적 URL ID에 SQL 형태를 넣어 인증 우회·타인 노출·DB 변경이 없음을 확인했다. 테스트의 동적 테이블명은 고정 목록만 사용한다. |
| 민감정보 | 앱의 고정 비밀번호 생성 코드를 제거했다. SECRET_KEY는 실행 시 난수 생성, 비밀번호는 Werkzeug 해시 검사. test_admin_students와 test_security에서 비밀번호·해시·서버 키가 주요 응답·헤더에 없고 DB 예외 상세가 응답·로그에 없음을 확인했다. 실제 키·비밀번호 값은 이 검증 기록에 적지 않았다. |

### 실행 명령과 실제 결과

아래 명령은 원본 앱 디렉터리에서 기존 가상환경으로 실행했다. 각 실행의 건너뜀은 0개다.

| 순서 | 명령 | 통과 / 실패 | 결과 |
| --- | --- | --- | --- |
| 수정 전 기준 | `.venv-wsl/bin/python -m pytest -q tests` | 54 / 0 | 25.62초, 종료 0 |
| 신규 시험 초안 | `.venv-wsl/bin/python -m pytest -q tests/test_security.py` | 1 / 6 | 5.95초, 종료 1. 기존 기본 계정 해시를 seed가 보존해 새 시험의 로그인 fixture가 일치하지 않는 문제도 포함. |
| fixture 보정 후 오류 재현 | `.venv-wsl/bin/python -m pytest -q --tb=no tests/test_security.py` | 4 / 3 | 6.07초, 종료 1. 계정 재생성·ID OverflowError·예외 로그 상세 노출 세 건 재현. |
| 수정 후 관련 보안 회귀 | `.venv-wsl/bin/python -m pytest -q tests/test_security.py tests/test_access.py tests/test_admin_grades.py tests/test_admin_students.py tests/test_academic.py` | 53 / 0 | 25.40초, 종료 0. 새 CLI 시험 추가 전 보안 시험 7개 포함. |
| 최종 전체 pytest | `.venv-wsl/bin/python -m pytest -q tests` | 62 / 0 | 33.49초, 종료 0 |
| 최종 신규 보안 시험 | `.venv-wsl/bin/python -m pytest -q tests/test_security.py` | 8 / 0 | 10.89초, 종료 0 |
| 최종 전체 unittest | `.venv-wsl/bin/python -m unittest discover -s tests -v` | 62 / 0 | 32.896초, OK, 종료 0 |

- 경로의 `[ASC]`를 그대로 유지했다. pytest에 상대 경로 `tests`를 명시한 위 명령들은 수집 오류 없이 실행되어 별도 설정 변경이 필요하지 않았다.
- 서버 재시작 직전 실행 중이던 unittest 및 신규 보안 pytest는 마지막 출력 연결이 끊겨 그 실행의 통과를 주장하지 않는다. 실행 중 프로세스가 없음을 확인하고 같은 명령으로 재실행했다. 위 최종 행들은 재실행 결과를 사용한다.

### 실제 DB 보존·남은 사항

- 실제 파일: `instance/students.sqlite3`.
- 작업 전 SHA256: `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`.
- 작업 후 SHA256: `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`.
- 두 해시가 같아 실제 DB 파일 보존을 확인했다. 실제 DB 재생성·테이블 추가·데이터 삭제·비밀번호 변경 없음.
- 브라우저 수동 검증은 수행하지 않았다. 이번 세션 검증은 Flask 테스트 클라이언트의 로그인·로그아웃 및 현재 쿠키 상태를 대상으로 하며, 로그아웃 전 별도 보관한 인증 쿠키의 재사용 검증은 포함하지 않는다.
- 기존 README에는 자동 데모 생성·고정 데모 로그인에 관한 과거 설명이 남아 있다. 기존 DB의 로그인은 보존되지만 새 DB의 계정은 기존 `seed-demo` 명령으로 명시적으로 준비해야 한다. 이 설명과 데모 자격정보 표기 정리는 요청에 따라 STEP 7로 남겼다. README 자체는 이번에 수정하지 않았다.
- 로컬 HTTP 바인딩과 SESSION_COOKIE_SECURE=False 설정은 기존 로컬 실습 환경 기준으로 유지했다. 이번 결과는 운영 배포 보안 인증을 의미하지 않는다.

- 최종 판정: 요청된 자동 보안 검증과 회귀 검증을 충족해 **STEP 6 완료**. 미해결 자동 테스트 실패는 없으며, 브라우저 수동 검증은 미실시로 구분한다. STEP 7 진행 가능 상태지만 이번에는 착수하지 않았다.


## STEP 6 추가 보완 — 로그아웃 쿠키 재사용·Windows 연결 정리 (2026-11-15)

### 확인·승인·원인

- 원본 WSL 경로·Windows C: 연결을 재확인했다. 루트 AGENTS.md, 프로젝트_작업기준.md, NEXT_TASKS.md, 이 문서와 실제 인증·성적·테스트 코드를 확인했다. Git 저장소는 없으며 앞선 변경을 보존했다. 참고본·README·템플릿은 수정하지 않았다.
- 실제 DB는 읽기 전용으로 users 컬럼(id, email, password_hash, role)을 확인했다. 테스트의 임시 DB 전환이 연결·요청보다 먼저 실행됨을 확인한 뒤 시험했다. 실제 DB에는 웹 요청·CLI·마이그레이션을 실행하지 않았다.
- 실제 로그인으로 발급한 학생·관리자 쿠키를 보관 → 정상 CSRF 로그아웃 302 → 새 클라이언트에서 이전 쿠키로 보호 페이지 요청 시 모두 200. session.clear()는 현재 쿠키만 비우며 별도 보관 쿠키의 서명을 취소하는 서버 상태가 없었다.
- 사용자가 컬럼 추가 코드·임시 DB 검증(실제 DB 변경 제외) 안에 `+yes`로 승인한 뒤 구현했다. 승인 범위: 기존 users에 auth_version INTEGER NOT NULL DEFAULT 0 CHECK(auth_version >= 0) 컬럼 1개, 새 테이블 없음. 실제 DB 적용은 승인·실행 범위에서 제외했다.
- Windows 오류 대상 테스트의 `with sqlite3.connect(...)`는 커밋·롤백을 처리할 뿐 연결 종료를 보장하지 않는다. sqlite3.Connection.__exit__ 설명 및 실제 코드를 확인했다. 별도 연결을 contextlib.closing으로 감싸 명시적으로 닫도록 수정했다. 정리 오류를 무시하거나 삭제 재시도로 숨기지 않았다.

### 구현과 영향

- app.py의 신규 DB 정의에 auth_version을 추가했다. 로그인은 DB 버전을 서명 쿠키에 저장한다. prepare_request는 매번 DB의 사용자·역할·버전을 다시 읽고 누락·잘못된 형식·불일치 버전이면 세션을 지운다. 공통 login_required·roles_required와 CSRF 검사는 유지한다.
- 로그아웃은 현재 사용자 버전을 바인딩 UPDATE로 1 증가시키고 커밋한 뒤 session.clear()한다. 저장 실패는 일반 오류 503, 동시 변경·버전 범위 오류는 409로 실패하며 성공한 척 쿠키를 비우지 않는다. 예외 상세·키·쿠키·비밀번호를 로그에 남기지 않는다.
- 무효화 범위는 **해당 사용자의 모든 기존 로그인 세션**이다. 다른 사용자의 버전은 바뀌지 않는다. 새로운 로그인은 증가한 버전을 받아 정상 작동하며, 다시 로그인해도 이전 쿠키는 복구되지 않는다.
- 재시작 지속성을 메모리 변수에 의존하지 않는다. 별도 Python 프로세스에 같은 임시 DB와 같은 서명 키를 전달해 폐기 쿠키의 조회 302·이전 CSRF 성적 POST 400, 다른 사용자 조회 200을 확인하는 시험을 추가했다. 같은 키를 쓰는 시험이므로 키 교체 효과를 무효화 근거로 삼지 않는다. 기존 앱은 실행마다 키를 난수 생성하므로 실제 기본 설정의 재시작은 모든 사용자의 재로그인도 요구한다. 이 기존 동작은 변경하지 않았다.
- 명시적 CLI `migrate-auth-version`은 기존 DB를 SQLite backup API로 별도 백업한 다음 컬럼을 추가한다. 기존 행·비밀번호·프로필·수강·성적은 보존하며 기존 행 버전은 0이다. 재실행은 변경·중복 백업 없이 종료한다. 마이그레이션 전 쿠키에는 버전이 없어 다시 로그인해야 한다.
- **웹 요청은 기존 DB에 컬럼을 자동 추가하지 않는다. 컬럼이 없는 DB에서는 인증을 열어 두지 않고 503 안내로 차단한다. 실제 DB는 여전히 구 스키마이므로 현재 새 코드로 실제 앱을 사용하려면 별도 실제 적용이 필요하다.** 사용자 요청대로 이번에는 실제 DB 마이그레이션을 실행하지 않았다.
- 실제 적용을 별도로 승인받았을 때 사용할 명령(이번 실제 DB에서는 미실행): `.venv-wsl/bin/python -m flask --app app migrate-auth-version`. 먼저 실행 중 서버를 종료하고 명령의 백업·성공 결과를 확인한 다음 재시작·재로그인한다. 이 명령은 실제 DB 해시를 바꾸므로 이번 보존 검증과 분리한다.

### 변경 파일·회귀 범위

- app.py: 버전 컬럼 정의, 명시적 백업·마이그레이션, 로그인·요청 인증 버전 검사, 지속적인 로그아웃 무효화.
- tests/test_security.py: 학생·관리자 쿠키 재사용 2개, 별도 프로세스·같은 사용자/다른 사용자 다중 로그인 1개(역할별 subTest 2개), 로그아웃 DB 저장 실패 1개, 기존 스키마 마이그레이션·백업·데이터 보존·재실행·구 쿠키 차단 1개 추가. 이전 로그아웃 시험의 DB 보존 기준점은 정상 로그아웃이 의도적으로 버전을 변경한 직후로 조정했다.
- tests/test_access.py, tests/test_academic.py, tests/test_admin_students.py, tests/test_admin_grades.py: 기존 signed-session fixture에 DB 발급 버전을 포함하도록 보정했다. 역할 위조·DB 역할 변경·삭제 계정·성적·CSRF 시험의 기대 보안 조건은 유지했다. tests/test_admin_grades.py의 별도 커밋 확인 연결은 closing으로 닫는다.
- 기록: 루트 NEXT_TASKS.md 및 이 문서만 갱신. STEP 7은 시작하지 않았다.
- 재사용 시험은 각 공격마다 새 클라이언트에 원본 쿠키를 다시 넣는다. 조회 실패 때의 쿠키 삭제가 다음 공격을 우연히 막는 것을 방지했다. 이전 쿠키+이전 CSRF 성적 POST 400, 이전 쿠키로 /login에서 새 CSRF를 받아도 인증 없음·성적 POST 302, 실패 요청 후 전체 DB dump 동일, 정상 재로그인 200을 학생·관리자 모두 확인한다.

### 실행 결과

앱 폴더에서 기존 .venv-wsl을 재사용했다. 아래 시험의 건너뜀은 모두 0개다.

| 단계 | 명령 | 결과 |
| --- | --- | --- |
| 쿠키 오류 재현 | `.venv-wsl/bin/python -m pytest -q --tb=short tests/test_security.py -k logged_out_cookie` | 통과 0·실패 2·선택 제외 8, 7.04초, 종료 1. 학생·관리자 모두 조회 200으로 실패. |
| 수정 전 전체 pytest | `.venv-wsl/bin/python -m pytest -q tests` | 통과 62·실패 2, 74.68초, 종료 1. 연결 closing 수정은 반영, 인증 버전 구현 전. |
| 수정 전 전체 unittest | `.venv-wsl/bin/python -m unittest discover -s tests -v` | 64개 실행·통과 62·실패 2, 66.516초, 종료 1. 위 쿠키 재사용 두 건. |
| 연결 종료 수정 단독 | `.venv-wsl/bin/python -m pytest -q tests/test_admin_grades.py` | 통과 14·실패 0, 19.26초, 종료 0. |
| 인증 버전 구현 중간 | `.venv-wsl/bin/python -m pytest -q --tb=short tests/test_security.py tests/test_access.py` | 통과 20·실패 1, 23.15초, 종료 1. 정상 로그아웃의 의도된 버전 변경을 기존 DB 불변 시험이 실패로 판단해 기준점을 로그아웃 후로 보정. |
| 수정 후 관련 시험 | `.venv-wsl/bin/python -m pytest -q --tb=short tests/test_security.py tests/test_admin_grades.py` | 통과 27·실패 0, 역할별 subTest 2개 통과, 40.90초, 종료 0. |
| 최종 전체 pytest | `.venv-wsl/bin/python -m pytest -q tests` | 통과 67·실패 0·역할별 subTest 2개 통과, 66.77초, 종료 0. |
| 최종 전체 unittest | `.venv-wsl/bin/python -m unittest discover -s tests -v` | 67개 실행·통과 67·실패 0, 65.287초, OK, 종료 0. |
| Windows 실행 환경 확인 | `.venv/Scripts/python.exe --version` | WSL UtilBindVsockAnyPort: socket failed 1, 종료 1. Windows Python이 시작되지 않아 Windows 테스트 미실행. |

Windows에서 사용자가 재시도할 명령(PowerShell, 원본 앱 폴더): `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. 기존 WinError 32의 Windows 재검증은 미완료이며 WSL의 통과를 Windows 통과로 표현하지 않는다.

### 실제 DB 보존·판정

- 작업 전후 실제 instance/students.sqlite3 SHA256은 모두 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`로 동일하다. 실제 컬럼·행·계정 비밀번호·학사정보는 변경하지 않았다. 마이그레이션과 백업은 임시 DB에서만 실행했다.
- **STEP 6 코드 보완·임시 DB의 WSL 검증은 완료했다. 실제 DB 적용 및 Windows 재검증은 미완료로 남겨 STEP 6 최종 완료 표시는 보류한다.** 이전 STEP 6 완료 판정은 쿠키 재사용 미검증 상태였으므로 이번 결과를 우선한다. STEP 7 미착수.


## STEP 6 실제 DB auth_version 적용 — 2026-11-15

### 승인·대상·사전 확인

- 사용자가 기존 users.auth_version 추가와 백업·검증을 실제 DB에 수행하도록 명시적으로 승인했다. DB 재생성·기존 데이터 삭제·비밀번호 변경·다른 스키마 변경은 범위에서 제외했다.
- 루트 AGENTS.md, 프로젝트_작업기준.md, NEXT_TASKS.md, 이 문서와 현재 app.py 및 테스트의 DB 경로 전환을 확인했다. Windows 원본 연결은 findmnt로 재확인했다. 앱 코드·기존 테스트·README·참고본은 수정하지 않았다.
- 실제 DB: `/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab/instance/students.sqlite3`. app.DATABASE.resolve()와 일치하며 적용 전 users 컬럼은 id, email, password_hash, role이었다. auth_version이 없어 적용 대상으로 판정했다.
- WSL ps에서 실행 중인 프로젝트 앱 서버는 발견하지 못해 종료한 기존 프로세스는 없다. 다른 프로세스는 종료하지 않았다. ss 포트 조회는 netlink 권한 오류, localhost:5000 연결 확인은 소켓 권한 오류로 불가했다. Windows 측 서버·리스너 존재 여부는 이 환경에서 확인하지 못했다.
- 사전 읽기 전용 확인: integrity_check=ok, foreign_key_check 위반 없음. 네 테이블의 원래 스키마·컬럼·외래키·행 수·기존 컬럼 데이터의 테이블 단위 SHA256을 확보했다. 비밀번호 해시·개인정보 원문은 출력하거나 비교 결과 파일에 기록하지 않았다.
- 비교 기준·검증 결과 파일: `instance/auth-version-verification-20261115.json`. 이 파일에는 스키마·건수·테이블 전체 데이터의 요약 해시·검증 결과만 있으며 원본 행 값은 없다.
- 기존 CLI는 users 컬럼 존재 검사 → SQLite backup API로 백업 및 연결 종료 → ALTER TABLE 컬럼 하나 추가 순서다. 이미 컬럼이 있으면 백업·변경 없이 종료한다. 앞선 임시 DB 회귀 시험으로 기존 데이터 보존·재실행 안전성을 검증한 코드이며 이번에도 실제 적용 후 재실행을 확인했다.

### 실제 적용과 데이터 보존

- 실행: `.venv-wsl/bin/python -m flask --app app migrate-auth-version` → 종료 코드 0, `Authentication version added. Existing data preserved; sign in again.`
- 생성 백업: `/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab/instance/students.backup-auth-20261115-174708-248147.sqlite3`.
- 백업은 읽기 전용으로 다시 열어 integrity_check=ok 및 변경 전 sqlite_master 전체 스키마 일치를 확인했다.
- 적용 후 users에 `auth_version INTEGER NOT NULL DEFAULT 0 CHECK(auth_version >= 0)` 컬럼 하나만 추가됐다. 기존 컬럼 정의·테이블·인덱스·외래키·제약과 나머지 DB 객체는 유지됨을 비교했다. 기존 사용자 5명 모두 auth_version=0이다.

| 테이블 | 적용 전 | 적용 후 | 기존 컬럼의 전체 데이터 비교 |
| --- | --- | --- | --- |
| users | 5 | 5 | 변경 전 기준=백업=적용 후. 기존 계정·비밀번호 해시·역할 보존 |
| profiles | 5 | 5 | 변경 전 기준=백업=적용 후. 모든 프로필 보존 |
| courses | 5 | 5 | 변경 전 기준=백업=적용 후. 모든 과목 보존 |
| enrollments | 12 | 12 | 변경 전 기준=백업=적용 후. 학생·과목·학기·성적·NULL 모두 보존 |

- 각 테이블의 기존 컬럼을 같은 순서로 읽어 백업과 직접 행 비교하고, 변경 전 테이블 요약 해시와도 비교했다. 새 auth_version은 별도로 전 행 0임을 확인했다. 적용 후 integrity_check=ok, foreign_key_check 위반 없음.
- 참고용 파일 SHA256: 적용 전 `9b0c2a7997c872526a30b514435840dce4c9511475e9a9bf5e9237e76b433a9c`, 적용 후 `9c1b8fd2ce028d91e0158835c6babec8717cb0faaadad90aa876877d7d80988c`. 승인된 스키마 추가로 파일 해시는 달라졌으며, **기존 데이터 보존 판정은 파일 해시 동일 여부가 아니라 위 스키마·건수·기존 컬럼 값 비교를 사용했다.**
- 같은 CLI를 재실행 → 종료 0, `Authentication version already present. No changes made.`. 적용 후 DB 파일 해시와 백업 목록이 그대로여서 중복 컬럼·백업 생성이 없음을 확인했다.
- 실제 DB에 테스트 계정 생성·성적 수정·데이터 삭제·비밀번호 변경을 하지 않았다. 실제 계정 로그인·로그아웃 POST도 자동으로 수행하지 않았다.

### 자동 테스트와 로그인 화면 확인

- 기존 가상환경을 재사용했으며 전체 자동 테스트의 각 setUp에서 실제 DB 대신 임시 DB로 전환함을 확인했다. 앱 프로세스 재시작·쿠키 재사용·다중 세션·마이그레이션·성적 변경 시험도 모두 임시 DB에서 실행했다.
- `.venv-wsl/bin/python -m pytest -q tests` → **67 passed, 2 subtests passed in 58.65s**, 실패·건너뜀 0, 종료 0.
- `.venv-wsl/bin/python -m unittest discover -s tests -v` → **Ran 67 tests in 56.314s, OK**, 통과 67·실패 0·건너뜀 0, 종료 0.
- `.venv-wsl/bin/python app.py` → 소켓 생성 시 `PermissionError: [Errno 1] Operation not permitted`, 종료 1. 이 환경에서 실제 HTTP 서버를 열 수 없어 서버·브라우저 화면 검증은 미완료다. 마이그레이션 실패가 아니라 실행 환경의 소켓 권한 제한이며 이 오류 후 추가 실제 DB 변경을 하지 않았다.
- 실제 DB를 연결한 `app.test_client().get('/login')` → **200**, 로그인 form·CSRF·Cache-Control: no-store 확인. 요청 전후 적용 후 DB 파일 해시가 같아 해당 조회로 DB가 변경되지 않음을 확인했다. 이 결과를 실제 네트워크·브라우저 접속 성공으로 표현하지 않는다.
- 기존 계정의 실제 로그인·조회·로그아웃과 Windows의 이전 WinError 32 재검증은 미실시다. 비밀번호·쿠키·키를 채팅으로 요구하거나 출력하지 않았다.

### 사용자 직접 확인 방법·현재 판정

1. 본인의 WSL 터미널에서 원본 앱 폴더로 이동한다: `cd '/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab'`.
2. `.venv-wsl/bin/python app.py`로 서버를 실행하고 브라우저에서 `http://127.0.0.1:5000/login`을 연다. 이번 도구 환경의 제한과 달리 본인 터미널에서도 소켓 오류가 나면 로컬 실행 환경의 네트워크 권한을 확인한다. 실제 DB 마이그레이션을 반복하거나 DB를 재생성할 필요는 없다.
3. 본인이 알고 있는 기존 계정 정보를 브라우저 로그인 폼에 직접 입력한다. 학생 본인 프로필·학사정보 또는 관리자 목록·상세를 조회한 후 화면의 로그아웃을 사용하고 보호 주소가 /login으로 이동하는지 확인한다. 실제 데이터 보존을 위해 성적 저장·seed-demo·계정 생성은 수행하지 않는다. 로그아웃 시 해당 사용자의 auth_version이 증가하는 것은 이번 보안 기능의 정상 동작이다.
4. Windows 정리 오류 재확인은 PowerShell의 원본 앱 폴더에서 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`로 수행한다. 테스트는 임시 DB를 사용한다.

- 실제 DB 적용·백업·기존 데이터 보존 검증은 완료했다. 전체 pytest 67개(+하위 시험 2개) 및 unittest 67개 통과를 확인했고, 테스트 종료 후 실제 DB·백업의 적용 후 파일 해시가 그대로이며 auth_version이 전부 0인 것도 재확인했다. 소켓 권한 때문에 실제 HTTP 서버 구동·브라우저 및 기존 계정 수동 확인은 미완료이고 Windows 재검증도 미완료다. STEP 6 최종 완료는 이 미확인 항목과 구분하며, STEP 7은 시작하지 않았다.


## STEP 7 착수 전 선행 조건 점검 — 2026-11-15

- 이번 요청은 STEP 6 완료 확인 후 README·기능/데이터구조 문서를 최종 정리하도록 조건을 두었다. 루트 AGENTS.md도 “각 단계 구현과 테스트를 완료한 뒤 다음 단계로 진행한다”고 정한다. 기존 기록의 실제 브라우저·Windows 미확인 항목을 임의로 완료 처리하지 않았다. 이 항목들의 완료를 뒷받침하는 후속 결과는 현재 연결된 파일에서 찾지 못했다.
- 확인한 자료: 루트 AGENTS.md, 프로젝트_작업기준.md, NEXT_TASKS.md, 이 문서, app.py, seed_data.py, 템플릿, 기존 테스트 6개 파일, requirements.txt·requirements-dev.txt 및 실제 DB 적용 검증 JSON. 실제 앱과 references/student-profile-lab-week3 참고본을 구분했고 참고본은 수정하지 않았다.
- 실제 DB는 mode=ro로 확인했다. users에 auth_version이 있고 네 테이블의 기존 컬럼 값은 승인된 적용 전 백업과 일치한다. 건수는 users 5·profiles 5·courses 5·enrollments 12, integrity_check=ok, foreign_key_check 위반 0이다. 기존 데이터 값을 출력하거나 기록하지 않았다.
- 백업 `instance/students.backup-auth-20261115-174708-248147.sqlite3`의 존재 및 적용 검증 기록의 해시 일치를 확인했다. 실제 DB는 스키마 적용 후 기록과 파일 해시가 같다. 이는 **이번 읽기 전용 점검 중 변경 없음**을 뜻하며, auth_version 추가 전의 파일 해시와 같아야 한다는 의미가 아니다. 스키마 적용 당시 기존 값 보존은 백업과 기존 컬럼 비교로 확인했다.
- 테스트 출처: 2026-11-15 원본 WSL의 기존 .venv-wsl(Python 3.14.4)에서 실행한 직전 실제 적용 기록 및 `instance/auth-version-verification-20261115.json`. `.venv-wsl/bin/python -m pytest -q tests`는 67 passed, 2 subtests passed in 58.65s; `.venv-wsl/bin/python -m unittest discover -s tests -v`는 Ran 67 tests in 56.314s, OK. 실패·건너뜀 0. 이번에는 전체 테스트를 재실행하지 않았다. 현재 테스트 메서드 수 67개와 각 fixture의 임시 DB 전환은 코드로 확인했다.
- 실제 서버 구동의 PermissionError(Operation not permitted), Windows 실행의 WSL socket 오류, 실제 브라우저·기존 계정 수동 확인 미완료 기록은 그대로 유지한다. Flask 테스트 클라이언트 /login 200을 실제 브라우저 로그인 성공으로 표현하지 않는다. 해당 결과 확인을 요청했으며 비밀번호·쿠키·학생 개인정보는 요구하지 않았다.
- 문서 대조에서 확인한 정리 대상: README의 자동 데모 생성·고정 로그인 안내와 가상환경 재생성 중심 실행 예시, README 및 기능/데이터구조 문서의 auth_version·마이그레이션 설명 누락, 기능/데이터구조 문서의 과거 미구현 목록. 인증·역할·HTTP 메서드·성적 허용값은 app.py의 라우트/데코레이터/상수와 템플릿 폼을 대조했다. seed_demo_data는 기존 계정의 비밀번호를 갱신하지 않음도 확인했다. 실제 비밀번호·키·쿠키·개인정보 값을 이 기록에 추가하지 않았다.
- 이번 변경은 **선행 점검 결과를 담은 NEXT_TASKS.md·VERIFICATION.md 두 문서**뿐이다. 조건부로 요청된 README·현재앱_기능과_데이터구조.md의 최종 개편은 아직 수행하지 않았다. 코드·테스트·가상환경·실제 DB·백업·적용 결과 JSON은 변경하지 않았고 seed-demo·마이그레이션·로그인·로그아웃 요청도 실행하지 않았다.
- 다음 확인: 실제 브라우저에서 기존 계정 로그인·조회·로그아웃 및 보호 화면 재접근 결과, Windows 원본 가상환경의 unittest 결과를 확보한다. 실행 방법은 직전 실제 적용 기록을 따른다. 확인되지 않은 항목을 완료로 바꾸지 않는다. **STEP 6 최종 완료 보류, STEP 7 최종 정리 보류, 3주차 전체 미완료.**


## 관리자 비밀번호 재설정 명령 준비 — 2026-11-15

- 사용자 요청: 실제 DB를 백업한 뒤 admin01@example.test 관리자 비밀번호만 본인의 터미널 숨김 입력으로 재설정하고 해당 계정의 기존 세션을 무효화한다. 비밀번호 원문을 인수·환경변수·코드·문서·로그·채팅에 저장하지 않는다.
- 지침·기존 코드·현재 users 컬럼과 대상 관리자 존재를 확인했다. 기존 auth_version을 재사용하며 스키마 변경은 없다. STEP 7 최종 문서 정리는 진행하지 않았다.
- 수정 app.py: `reset-admin-password` CLI, `_read_admin_password`, `_backup_admin_reset`. 추가 tests/test_admin_password.py: 임시 DB 보안·보존 테스트 8개. 기록은 이 문서와 루트 NEXT_TASKS.md만 갱신했다.
- 입력: 실제 TTY에서 getpass로 새 비밀번호를 숨김 입력하고 재입력 확인한다. 비TTY·리다이렉션·빈 값·공백뿐인 값·불일치는 거부한다. getpass의 숨김 입력 실패 경고를 예외로 처리해 화면에 입력을 노출하는 대체 입력을 금지한다. 비밀번호 CLI 인수·환경변수 옵션은 제공하지 않는다.
- 처리: 기존 DB만 mode=rw로 열고 BEGIN IMMEDIATE로 다른 쓰기를 차단한다. 대상 이메일과 DB 역할 admin·버전 범위를 확인한다. 별도 읽기 전용 연결로 SQLite backup API를 사용해 백업하고 무결성을 확인한 뒤, Werkzeug generate_password_hash 결과와 auth_version+1만 대상 계정에 바인딩 UPDATE한다. 새 테이블·계정 생성은 없다.
- 결과 검증: 트랜잭션 안에서 네 테이블의 변경 전후 값을 비교하여 대상의 password_hash·auth_version 외 변경이 있으면 롤백한다. 백업 실패·DB 쓰기 오류·결과 불일치는 일반 오류로만 출력하며 비밀번호·해시·DB 예외 상세를 로그에 남기지 않는다. 성공은 커밋 후에만 알린다. 모든 별도 연결은 closing으로 닫는다.
- 무효화 범위: 해당 관리자의 모든 기존 세션. 다른 계정의 해시·버전·기존 세션과 학사정보는 유지한다. 앱의 기존 매 요청 DB 버전 검사를 사용하며, 실행 중인 앱을 재시작할 필요는 없다. 앱 재시작 시 모든 사용자 재로그인이 필요한 기존 서명 키 동작과 혼동하지 않는다.

### 실제 DB 사전 백업과 보존

- 실제 사전 백업: `/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab/instance/students.backup-admin-password-20261115-181029-049561-1596a263.sqlite3`.
- 백업 무결성 검사와 원본·백업의 전체 DB dump 비교를 수행해 스키마·모든 기존 값이 같음을 확인했다. 실제 비밀번호 재설정 명령은 실행하지 않았고 본인 입력을 기다리는 상태다.
- 이번 작업 시작·백업·임시 DB 시험 전후 실제 DB SHA256: `a6fc7f04dcdb953429d42c61063bcc4d4c43d83ccb801e2f8c94de5f9e9d586c`. 전체 임시 DB 테스트 종료 후에도 실제 DB 파일 해시가 같고 원본과 사전 백업의 전체 dump가 일치함을 재확인했다. 이전 auth_version 적용 당시 해시와 비교해 이번 변경을 판단하지 않는다.
- 사전 백업 결과 기록: `instance/admin-password-reset-preparation-20261115.json`(경로·파일 해시·판정만 포함). CLI를 본인이 실행하면 변경 직전의 별도 백업을 새로 생성하므로 그때의 최신 상태도 보존된다. 백업 파일에는 계정 해시와 기존 데이터가 있으므로 원본 DB와 함께 보관한다.

### 검증 결과

- `.venv-wsl/bin/python -m pytest -q tests/test_admin_password.py` → **8 passed in 11.04s**, 실패·건너뜀 0, 종료 0.
- 새 테스트는 임시 DB에서 랜덤으로 만든 비밀번호만 사용한다. 백업 내용·대상 두 컬럼만 변경·이전 쿠키 조회/성적 POST 차단·기존 비밀번호 실패·새 비밀번호 로그인·다른 학생 기존 세션 유지·학사정보 보존을 검증했다. 대상 누락·학생으로 바뀐 대상·DB 없음·백업 실패·저장 오류·트리거의 다른 데이터 변경·비TTY 입력·불일치·빈 입력·숨김 입력 실패를 검증했다.
- `.venv-wsl/bin/python -m pytest -q tests` → **75 passed, 2 subtests passed in 88.18s**, 실패·건너뜀 0, 종료 0.
- `.venv-wsl/bin/python -m unittest discover -s tests -v` → **Ran 75 tests in 87.050s, OK**, 통과 75·실패 0·건너뜀 0, 종료 0.
- `.venv-wsl/bin/python -m flask --app app reset-admin-password --help` → 종료 0, 비밀번호를 전달하는 옵션이 없음을 확인했다. 실제 DB를 수정하지 않는다.
- 숨김 입력 테스트는 getpass·TTY를 모의했고 실제 새 비밀번호를 사용하지 않았다. 사용자 터미널의 실제 입력·실제 비밀번호 변경·브라우저 로그인 결과는 아직 미확인이다. Windows에서 재실행하지 않았다.

### 사용자 실행 방법

본인의 WSL 터미널에서 다음을 실행한다. 실행 중인 앱을 재시작할 필요는 없으며 별도 터미널 창에서 실행할 수 있다.

```bash
cd '/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab'
.venv-wsl/bin/python -m flask --app app reset-admin-password
```

새 비밀번호를 화면에 표시되지 않는 입력란에서 두 번 입력한다. 비밀번호를 명령 뒤에 붙이거나 파일·채팅으로 전달하지 않는다. 성공하면 백업 경로와 완료 문구만 표시된다. 그 뒤 기존 관리자 이메일과 본인이 입력한 새 비밀번호로 브라우저에 로그인한다. 실패 시 실제 변경은 롤백되며 먼저 표시된 오류 원인을 확인한다. 이번 기록은 명령 준비 완료를 뜻하며 실제 계정의 변경 완료를 뜻하지 않는다. STEP 6의 수동 검증·Windows 재검증 및 STEP 7 상태는 별도로 유지한다.


## 사용자 실행 후 관리자 비밀번호 변경 확인 — 2026-11-15

- 사용자가 본인 터미널에서 재설정했다고 알린 뒤 실제 DB와 실행 직전 신규 백업을 mode=ro로 비교했다. 비밀번호 원문을 요구하거나 원문·해시 값을 출력하지 않았다.
- 실행 시 생성된 백업: `/mnt/c/Users/hsy09/Downloads/[ASC]_agent/student-profile-lab/instance/students.backup-admin-password-20261115-181426-976347-cfeed91a.sqlite3`. 백업 무결성 검사 통과.
- admin01@example.test의 DB 역할은 admin이며 password_hash가 백업과 달라졌고 Werkzeug가 사용하는 해시 저장 형식임을 확인했다. auth_version은 0 → 1로 증가했다. 현재 공통 요청 검사에서 이전 인증 버전이 거부되는 조건이 반영됐다. 실제 보관 쿠키를 받아 재사용 시험하거나 실제 비밀번호로 로그인한 것은 아니다.
- users 5·profiles 5·courses 5·enrollments 12행 유지. 대상 관리자의 password_hash·auth_version 외 모든 컬럼 값과 다른 세 테이블 전체 값은 백업과 동일하다. 스키마 동일, integrity_check=ok, foreign_key_check 위반 0.
- 이번 확인은 읽기 전용이다. 실제 DB 파일 SHA256은 확인 전후 동일했다. 전체 자동 테스트는 재실행하지 않았으며 최신 자동 시험 결과는 앞선 pytest 75개(+하위 시험 2개)·unittest 75개 통과 기록이다.
- 실제 DB 변경 확인은 완료했다. 본인이 새 비밀번호로 브라우저에서 로그인·조회·로그아웃한 결과와 Windows 재검증은 아직 별도 확인이 필요하며 STEP 6/7 상태를 임의로 완료 처리하지 않았다.


## README 간결화·3주차 전체 범위 대조 — 2026-11-15

- 사용자 요청에 따라 README.md의 실행·데모 로그인·경로와 데이터 설명을 간결하게 정리하고 STEP 1~7 진행 결과 표를 추가했다. 현재 구현의 기능·권한·주요 라우트·네 테이블 컬럼/관계·성적 수정·인증 버전·보안 검증·문서 정리 내용을 모두 포함했다.
- 실행은 기존 WSL .venv-wsl과 Windows .venv를 재사용하도록 안내했다. 명령을 줄별 코드 블록으로 표시하고 종료 방법 Ctrl+C를 추가했다. 일반 웹 요청이 데모 계정을 자동 생성한다는 과거 설명은 실제 initialize_database/seed-demo 코드에 맞춰 제거했다.
- 사용자가 이번 README에 명시적으로 요청한 로컬 학생 데모 비밀번호는 실제 학생 네 계정의 Werkzeug 해시와 읽기 전용 비교로 일치를 확인한 뒤 반영했다. 관리자 비밀번호는 기재하지 않았다. 기존 비밀번호 비기록 방침에 대한 이번 예외는 사용자가 요청한 README의 학생 로컬 데모 안내에 한정하며, 해시·다른 자격정보는 출력하지 않았다. 비밀번호가 바뀌면 문서도 갱신해야 함을 명시했다.
- 코드 app.py·static/history-privacy.js·의존성 파일·기존 검증 기록과 실제 DB 스키마(mode=ro)를 대조했다. AST 기반 검사로 라우트 9개와 CLI 4개가 README에 모두 포함됨을 확인했다. STEP 1~7 표 및 로컬 문서 링크 존재 검사 통과.
- 인용 결과는 기존 WSL 기록의 최신 전체 pytest 81 passed, 2 subtests passed in 53.06s와 사용자 Windows/브라우저 보고다. 이번 문서 변경에서는 앱 전체 테스트를 재실행하지 않았다. 사용자 정정 후 뒤로 가기 개인정보 미노출 결과와 추가 스크립트 실제 Chrome 효과의 미확인 제한을 구분했다.
- 수정 파일: README.md, 루트 NEXT_TASKS.md, VERIFICATION.md. 앱 코드·테스트·실제 DB·백업·참고본·가상환경은 변경하지 않았다. 실제 DB SHA256은 확인 전후 b022123b235a02e5c95275e64a6692a652f53e17bb3047771d9287adddf9fd70로 동일하다.
- 기존 STEP 1~7 완료 판정을 유지한다. 실제 학생 비밀번호의 현재 일치는 확인했지만 사용자가 reset-student-passwords를 언제 실행했는지나 변경 직전 백업 대비 보존 결과까지 이번 점검으로 확인한 것은 아니다. 과거 CLI 준비 기록을 임의로 실행 완료로 변경하지 않는다.
