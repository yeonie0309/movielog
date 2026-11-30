# 릴리스 Smoke Test 결과

2026-12-01, Android 17 / API37.1 arm64, Pixel7 프로필 MovieLog_Week10.
`lib/main.dart` release APK, `com.lea.movielog`, 1.0.0+1.

| 워크북 단계 | 결과 | 실제 증거 |
|---|---|---|
| 1. 앱 시작 | 성공 | 01-launcher-icon.png, release-cold-start.mp4 |
| 2. 네이티브 Splash → W8 세션 Splash 구분 | 성공 | 02-native-splash.png, 02b-flutter-session-splash.png, release-session-restore.mp4 |
| 3. 로그인 화면 또는 홈 진입 | 성공 | 03-release-login.png, 16-release-session-restored.png |
| 4. 로그인 성공 | 성공 | 전용 테스트 계정으로 설치 앱 로그인, 04-release-home.png |
| 5. 인기 영화 최대5개 | 성공 | 실제 TMDB 홈 표시04, MovieHomeViewModel의 take(5), 기존 Popular 경계 테스트 통과. 화면은 대표1개+가로 목록4개 구성 |
| 6. 목록·검색 조회 | 성공 | 05-release-movies.png, 06-release-search.png, 실제 Batman 검색 |
| 7. 영화 상세 | 성공 | 07-release-detail-before.png |
| 8. 즐겨찾기 등록·해제 | 성공 | 08-release-favorite-added.png, 11-release-favorite-removed.png |
| 9. 마이페이지의 내 즐겨찾기 | 성공 | 10-release-my-favorites.png, 해제 후 12-release-favorites-empty.png |
| 10. About 출처·버전·복귀 | 성공 | 13-release-about.png, 연속 영상의 뒤로가기 |
| 11. 로그아웃 | 성공 | 14-release-logged-out.png |
| 12. 보호 화면 차단 | 성공 | 로그아웃 후 뒤로가기·앱 재진입 시 로그인 유지15, 보호 경로 단위 테스트 |

핵심 흐름 연속 영상: **release-smoke-flow.mp4** (약87초).
로그인 비밀번호 입력은 녹화에서 제외했다. 실제 설치 앱의 입력·로그인으로 검증했으며 가짜 AuthViewModel을 주입하지 않았다.

## 추가 확인과 정확한 범위

- 서명: apksigner 통과, upload 인증서 SHA-256 일치, DEBUGGABLE 없음.
- 재빌드: 최초 정상 빌드와 최종 재빌드의 APK SHA-256이 같음.
- 실제 TMDB/워크북 API, 영화 포스터와 Manrope, 하단 탭, 자식 화면의 뒤로가기, 즐겨찾기 목록 갱신, 세션 복원 확인.
- W8 세션 Splash 구분 영상만 에뮬레이터 지연500ms를 주고 바로 `none`으로 복원했다. 일반 흐름은 기본 네트워크다.
- Flutter 자동 테스트114개에는 이전 주차의 입력·중복 확인·평점 CRUD·로컬 저장·오류/응답 역전·세션 분리도 포함된다. 이 자동 테스트를 이번 release APK에서 모든 예외 상황을 직접 재현한 것으로 표시하지 않는다.
- iOS 컴파일·시뮬레이터·IPA·스토어: 미검증. 전체 Xcode/CocoaPods가 없고 실제 무서명 빌드 중단.
- 어댑티브 아이콘 전후 비교: 미선택. 기본 런처 아이콘 생성만 수행.
- Android11 이하, Android 실기기, Play 내부 테스트: 미검증.
- 테스트 회원의 즐겨찾기는 모두 해제했고 평점을 새로 만들지 않았으며 앱은 로그아웃 상태다. 외부 워크북 서버에는 테스트 회원1개가 남아 있다. 회원 삭제 API를 제공받지 않았으므로 삭제했다고 주장하지 않는다.
