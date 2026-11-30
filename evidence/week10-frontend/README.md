# 10주차 프론트엔드 증빙

작성 순서·복사할 문구·체크 여부: [제출 가이드](../../WEEK10_FRONTEND_SUBMISSION_GUIDE.md).

사진01~16은 실제 **일반 main.dart 릴리스 APK**의 Android 화면이며, 02·02b는 실제 녹화에서 추출한 원본 프레임이다. 사진17~20은 실제 CLI/JSON 원문 뷰어의 브라우저 캡처로 터미널 화면이 아니다.

| 사진 | 내용 | 넣을 곳 |
|---|---|---|
| 01-launcher-icon.png | Android 런처의 MovieLog 아이콘 | 스터디 인증, Required A |
| 02-native-splash.png | OS 네이티브 시작 화면 | 스터디 인증, Required A |
| 02b-flutter-session-splash.png | Flutter W8 로그인 상태 확인 | Required A, native 화면과 구분 |
| 03-release-login.png | 설치 앱의 로그인 화면 | 스터디 인증, Required E |
| 04-release-home.png | 실제 로그인 후 TMDB 홈 | 스터디 인증, Required E |
| 05-release-movies.png | 실제 영화 목록 | Required E |
| 06-release-search.png | 실제 Batman 검색 결과 | Required E |
| 07-release-detail-before.png | 상세, 즐겨찾기 전 | Required E |
| 08-release-favorite-added.png | 즐겨찾기 등록 | Required E |
| 09-release-my-page.png | 앱 정보 아이콘이 있는 마이페이지 | Required C/E |
| 10-release-my-favorites.png | 등록한 영화가 내 목록에 표시 | Required E |
| 11-release-favorite-removed.png | 즐겨찾기 해제 후 아이콘 | Required E |
| 12-release-favorites-empty.png | 해제 후 돌아온 목록이 빈 상태 | Required E |
| 13-release-about.png | 설치 버전과 TMDB 출처 | 스터디 인증, Required C |
| 14-release-logged-out.png | 로그아웃 후 로그인 | Required E |
| 15-release-protected-blocked.png | 뒤로가기·앱 재진입 후에도 로그인 | Required E |
| 16-release-session-restored.png | 앱 종료·재실행 후 로그인 복원 | 추가 검증 |
| 17-analyze-test.jpg | 실제 분석 결과·114 테스트 원문 | 스터디 인증 |
| 18-apk-signature-install.jpg | 실제 빌드·APK 서명·지문 비교·설치 정보 | 스터디 인증, Required D/E |
| 19-configuration-security.jpg | 실제 버전·생성 설정·토큰 가림·Git 점검 | 스터디 인증, Required A/B |
| 20-release-verification.jpg | 실제 설치본 전체 흐름 검사 결과 | Required E, 제출 결과표 |
| 21-pr-created.jpg | 실제 생성된 PR #23 | 제출 양식 PR 링크 아래 |

## 영상

- `release-cold-start.mp4`: 실제 런처 시작 → OS Splash → 로그인.
- `release-session-restore.mp4`: native → W8 세션 확인 → 로그인 복원. 구분 촬영만 임시500ms 지연, 촬영 후 기본으로 복원.
- `release-smoke-flow.mp4`: 실제 로그인 후 홈에서 검색·즐겨찾기 왕복·About·로그아웃·접근 차단까지 연속 영상, 약87초.
- `release-favorites-about.mp4`, `release-logout-protection.mp4`: 위 과정의 보조 영상.

개인 이메일 대신 example.com의 자동 생성 테스트 회원을 사용했다. 로그인 입력 구간은 영상에서 제외했으며 토큰·비밀번호는 기록하지 않았다.

## 원문

- `flutter-analyze.txt`, `flutter-test.txt`: 실제 명령 출력.
- `apk-build.txt`, `apk-rebuild.txt`: 실제 정상 빌드와 재현 빌드.
- `apk-build-first-attempt.txt`: 공유 자동 생성 파일 경합으로 실패했던 원문.
- `apksigner.txt`, `signature-check.json`, `apk-metadata.txt`, `installed-package.txt`: 실제 APK·인증서·설치 정보.
- `installed-release-flow.json/txt`: 실제 설치 APK의 UI 검증과 각 증거·시점.
- `security-check.json/txt`: 로컬 비밀 값·Git·asset 점검. 실제 토큰은 포함하지 않음.
- `ios-unsigned-build.txt`: 실제 선택 미션 시도 실패. iOS 성공 증빙으로 사용하지 않음.
- `smoke-test.md`: 워크북12단계의 성공·미검증 범위.

**APK와 private key는 이 폴더·Git·PR에 넣지 않는다.** APK는 .env 토큰 asset을 포함하는 개인 실습용 파일이다.

최종 PR: https://github.com/yeonie0309/movielog/pull/23
