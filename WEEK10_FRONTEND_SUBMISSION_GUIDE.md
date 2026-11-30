# 10주차 프론트엔드 — 원본 워크북 작성 가이드

대상: MakeUs → PE (Mobile) A팀 → 레아의 워크북 → **10주차 - 앱 완성도 점검과 릴리스**.

원본: https://app.notion.com/p/makeus-challenge/10-f84b57f4596b837783a4017d869fe23e

최종 PR: https://github.com/yeonie0309/movielog/pull/23
브랜치: codex/week-10-frontend → codex/week-9-backend.

원본 노션과 UMC 제출은 수정·진행하지 않았다. 아래 순서대로 본문을 보존하며 사진·영상 파일 자체를 첨부한다. 파일명만 적은 것은 첨부가 아니다.

## 1. 학습 목표 / 스터디 인증

학습 목표는 본인이 읽고 설명 가능한지 확인한다. 이 페이지의 스터디 인증은 아래 실행·설정 증빙을 요구한다. 실제 모임 사진을 별도로 요구받으면 본인의 스터디 사진도 추가한다.

첨부 위치와 파일:

| 워크북 문구 | 넣을 사진·영상 |
|---|---|
| analyze와 가능한 test 결과 | `17-analyze-test.jpg` + 원본 `flutter-analyze.txt`, `flutter-test.txt` |
| version·표시명·아이콘 생성 설정 | `19-configuration-security.jpg` |
| .env·.gitignore, 토큰 가림 | `19-configuration-security.jpg` + `security-check.json` |
| APK 빌드·경로 | `18-apk-signature-install.jpg` |
| 홈 화면 아이콘·네이티브 Splash | `01-launcher-icon.png`, `02-native-splash.png` |
| 설치 환경·앱 실행 | `04-release-home.png`, `18-apk-signature-install.jpg` |
| 네이티브와 W8 세션 Splash 구분 | `02-native-splash.png`, `02b-flutter-session-splash.png`, `release-session-restore.mp4` |
| 로그인·홈·검색·즐겨찾기·About·로그아웃 | `release-cold-start.mp4`, `release-smoke-flow.mp4`와 사진03~15 |
| About 출처 | `13-release-about.png` |

사진17~20은 **실제 CLI 원문·검증 JSON을 표시한 브라우저 뷰어 캡처**다. 터미널 화면 캡처라고 쓰지 않는다. 화면에도 이를 표시했다. 실제 앱 사진01~16과 영상은 **테스트용 화면이 아니라 `lib/main.dart`로 빌드·설치한 서명된 release APK**에서 촬영했다.

환경 설명 — 복사:

> Android Emulator MovieLog_Week10, Pixel 7 프로필, Android 17 / API 37.1, arm64에서 확인했다. 앱 식별자는 com.lea.movielog, 표시명 MovieLog, 버전 1.0.0 (빌드1)이다. 기존 Pixel_7의 개발 앱과 저장 데이터는 보존하고 별도 가상 기기에 설치했다. Android UI Automator로 실제 설치 앱을 조작했으며 실제 워크북 v8와 TMDB에 연결했다. 가짜 인증·영화 데이터를 주입하지 않았다.

영상 범위 — 복사:

> release-cold-start.mp4는 런처 아이콘 → 네이티브 Splash → 로그인 화면이다. release-smoke-flow.mp4는 로그인 성공 후 홈 → 영화 목록 → Batman 검색 → 상세 → 즐겨찾기 등록 → 마이페이지 목록 → 해제·빈 목록 → About → 로그아웃 → 재진입 차단까지 약87초의 연속 화면이다. 비밀번호 입력 구간은 녹화하지 않았으며 로그인 성공은 실제 설치본 UI 조작과 사진04로 확인했다. 화면의 example.com 주소는 자동 생성한 테스트 회원으로 개인 이메일이 아니다.

## 2. Essential / Guided Practice

기존 설명과 예제는 지우지 않는다. Guided A/B 아래 작성 영역이 있다면 다음 문구와 사진17~20을 추가한다.

> AppInfoService가 package_info_plus로 설치 버전과 빌드 번호를 읽고 AboutViewModel이 로딩·실패·재시도 상태를 관리한다. /my/about를 루트 Navigator의 자식 페이지로 열어 하단 탭을 숨기고 뒤로가기로 마이페이지에 돌아오도록 했다. 신규 텍스트는 AppTextStyles와 기존 Manrope 테마를 사용한다. 기존 로고를 flutter_launcher_icons와 flutter_native_splash로 생성했고 Android 12+ 시작 화면은 android_12 배경과 런처 아이콘을 사용한다. release Manifest에 INTERNET을 선언했다.

> Flutter 테스트114개 통과, analyze 오류·경고0·기존 0주차 avoid_print info2개이다. upload 인증서 SHA-256과 APK 인증서 SHA-256을 비교해 일치를 확인했다. 이름만 보고 release 서명이라고 판단하지 않았다. 실제 APK 설치와 실행·기능 확인을 각각 구분해 기록했다.

## 3. Required Mission — 각 A~E 안에

### A. 앱 정보·아이콘·네이티브 Splash

붙일 글:

> 표시명 MovieLog, version 1.0.0+1, namespace/applicationId/MainActivity package는 com.lea.movielog로 일치한다. main Manifest에 INTERNET이 있다. 기존 MovieLog 로고를 assets/icon/app_icon.png로 준비해 아이콘과 네이티브 Splash를 생성했다. 배경은 AppColors.warmWhite와 같은 #FAF9F5다. 검증 기기는 Android17/API37.1이다. OS가 그리는 가운데 로고 화면과 Flutter에서 로그인 상태를 확인하는 W8 화면은 서로 다르다.

사진: **01, 02, 02b, 19**. 세션 Splash 구분 영상은 **release-session-restore.mp4**.

> 세션 화면 구분 촬영에만 에뮬레이터 네트워크 지연500ms를 적용했고 즉시 none으로 복원했다. 앱 코드에 인위적인 대기 시간을 넣지 않았다. 일반 Smoke Test는 기본 네트워크에서 수행했다. Android11 이하·실기기는 별도 실행하지 않았다.

### B. 환경값과 민감정보

> .env에는 TMDB_ACCESS_TOKEN이 있으며 assets로 포함되어 실제 release 앱에서 TMDB 조회가 성공했다. .env·key.properties·서명 키는 Git 추적·이력에 없고 ignore 규칙을 확인했다. 캡처·로그·PR에는 토큰 원문, JWT, 비밀번호, 개인 이메일, 서명 키 위치를 넣지 않았다. 다만 asset으로 묶인 .env는 APK에서 추출될 수 있다. 따라서 이 APK는 개인 실습용으로 로컬에만 보관하며 Git·PR·공개 배포에 첨부하지 않는다. 실제 서비스에서 비밀 유지가 필요한 외부 API 키는 서버에서 관리해야 한다.

사진: **19**, 원문: **security-check.json**. `.env` 원본을 노션에 업로드하지 않는다.

### C. TMDB 출처 표기

> 마이페이지의 ⓘ → /my/about → 뒤로가기로 마이페이지 복귀를 확인했다. 설치 정보에서 읽은 버전 1.0.0 (1), MovieLog 이름·로고, 더 작은 공식 TMDB 로고와 지정된 영문 출처 문구가 표시된다. 버전 값을 화면에 하드코딩하지 않았다.

사진: **09, 13**. 영상: **release-smoke-flow.mp4**.

### D. Android 서명과 릴리스 APK

> 프로젝트 밖의 upload 키와 Git에서 제외된 android/key.properties로 release signing을 구성했다. 서명 설정이 없으면 release 빌드를 실패시키며 debug 키로 대체하지 않는다. flutter build apk --release로 APK를 생성했고 apksigner verify --verbose --print-certs가 통과했다. APK와 로컬 upload 인증서의 SHA-256 지문이 일치한다.

사진: **18**. 원문: **apk-build.txt, apksigner.txt, signature-check.json**.

APK 위치: `build/app/outputs/flutter-apk/app-release.apk` — **개인 로컬 파일, 노션·GitHub 업로드 금지**.

### E. 설치와 Smoke Test

> 기존 개발 앱과 서명 충돌이 있어 기존 데이터를 지우지 않고 별도 검증용 기기에 설치했다. 실제 릴리스 앱에서 워크북 12단계를 확인했다. 즐겨찾기는 등록 뒤 목록에 나타나고, 해제 뒤 빈 목록으로 새로고침된다. About 뒤로가기와 로그아웃 후 뒤로가기·앱 재진입 차단을 확인했다. 검증 후 테스트 회원의 즐겨찾기는 해제했고 앱은 로그아웃 상태로 두었다.

사진: **03~16, 20**, 영상: **release-cold-start.mp4, release-smoke-flow.mp4**.

12단계 결과표는 **smoke-test.md**를 복사한다. 프로그램 내부 체크12개와 워크북의 시작·로그인 포함12단계는 묶는 방식이 달라 동일 번호로 혼동하지 않는다.

## 4. Challenge Mission

- iOS: **완료 체크하지 않는다.** 전체 Xcode와 CocoaPods가 없으며 실제 무서명 빌드 명령은 `Application not configured for iOS`로 중단됐다. iOS 설정·생성 에셋은 준비했으나 컴파일·시뮬레이터·IPA·스토어는 미검증이다. `ios-unsigned-build.txt` 참고.
- 어댑티브 아이콘: **선택하지 않았으므로 체크하지 않는다.** 기본 런처 아이콘은 적용했지만 전경/배경 분리·전후 비교 미션은 수행하지 않았다.

## 5. 트러블슈팅 기록

### 이슈1 — 릴리스 Java 컴파일 실패

```text
문제 상황: 첫 Android 릴리스 빌드에서 테스트 플러그인 참조로 Java 컴파일이 실패했다.
실행한 명령: flutter build apk --release
사용한 플랫폼/기기: macOS, Flutter3.47.4, Android release 빌드
오류 메시지: package dev.flutter.plugins.integration_test does not exist
확인한 파일: GeneratedPluginRegistrant.java, pubspec.yaml, Gradle 빌드 출력
원인: 테스트와 릴리스 빌드를 동시에 실행해 공유 자동 생성 파일이 갱신되는 순서가 겹쳤다.
수정 내용: 테스트와 빌드를 순차 실행하고 flutter clean → flutter pub get 후 다시 빌드했다. 생성 Java 파일을 직접 수정하지 않았다.
다시 실행한 명령: flutter test --reporter expanded / flutter clean / flutter pub get / flutter build apk --release
결과: 전체 테스트 통과, 실제 서명 APK 생성과 설치·Smoke Test 성공.
남은 미검증: 다른 Flutter SDK 버전에서의 자동 생성 동작은 별도 확인하지 않았다.
```

근거: `apk-build-first-attempt.txt`, `flutter-test.txt`, `apk-build.txt`.

### 이슈2 — 기존 개발 앱과 서명 충돌

```text
문제 상황: 새 upload 키로 서명한 APK를 기존 Pixel_7에 덮어 설치할 수 없었다.
실행한 명령: adb install -r build/app/outputs/flutter-apk/app-release.apk
사용한 플랫폼/기기: 기존 Pixel_7 Android 에뮬레이터
오류 메시지: INSTALL_FAILED_UPDATE_INCOMPATIBLE: Existing package com.lea.movielog signatures do not match newer version
확인한 파일: APK 인증서, 기존 개발 앱 설치 상태
원인: 동일 applicationId의 기존 앱과 새 APK의 서명 인증서가 다르기 때문이다.
수정 내용: 기존 앱·사용자 데이터를 삭제하지 않고 MovieLog_Week10 전용 가상 기기를 만들어 설치했다.
다시 실행한 명령: adb -s emulator-5556 install -r build/app/outputs/flutter-apk/app-release.apk
결과: Success, 앱 이름·버전·인터넷 권한·실제 로그인과 핵심 기능 확인. DEBUGGABLE 플래그 없음.
남은 미검증: 실기기와 기존 키를 사용하는 업데이트 배포는 별도 수행하지 않았다.
```

참고: [Flutter Android 배포](https://docs.flutter.dev/deployment/android), [Android 앱 서명](https://developer.android.com/studio/publish/app-signing), [시작 화면 패키지](https://pub.dev/packages/flutter_native_splash), [앱 버전 패키지](https://pub.dev/packages/package_info_plus), [TMDB 출처](https://developer.themoviedb.org/docs/faq).

## 6. 최종 체크리스트

기술 결과에 관한 **앞의7개는 사진·영상·표를 첨부하고 내용을 확인한 후 체크 가능**하다. analyze의 기존 info2개는 숨기지 않는다. ‘설명할 수 있음’은 위의 OS Splash와 Flutter 세션 화면 차이를 본인이 확인한다.

마지막 Challenge 항목은 선택한 경우에만 제출한다는 안내다. iOS·어댑티브 아이콘 미완료를 완료로 체크하지 않는다. 실제 스터디 참석이나 본인의 설명 능력을 자동 검증했다고 적지 않는다.

## 7. 제출 양식 — 아래를 복사하고 각 줄 아래에 실제 파일을 첨부

```text
PR 링크: https://github.com/yeonie0309/movielog/pull/23 (사진21 첨부 가능)
앱 아이콘·네이티브 Splash 화면: 사진01·02·02b 첨부. Android17/API37.1.
앱 정보 화면(버전·TMDB 출처): 사진13 첨부. 1.0.0 (1), 공식 로고·영문 출처.
analyze·test 결과와 version·앱 이름 설정 화면: 사진17·19 첨부. Flutter114개 통과, 오류·경고0·기존 info2개.
.env·.gitignore 점검 화면(토큰 가림): 사진19와 security-check.json 첨부. 실제 .env 원본은 첨부하지 않음.
APK 빌드 명령·경로와 서명 확인 화면: 사진18 첨부. flutter build apk --release, build/app/outputs/flutter-apk/app-release.apk, upload 인증서 SHA-256 일치.
APK 설치·실행 화면(실행 환경 포함): 사진04·18 첨부. MovieLog_Week10, Pixel7 프로필, Android17/API37.1 arm64.
릴리스 Smoke Test 영상: release-cold-start.mp4 + release-smoke-flow.mp4 첨부. 로그인 입력 구간은 제외, 성공 후 흐름은 연속 녹화.
Smoke Test 결과표(성공/실패/미검증): smoke-test.md 표 복사 + 사진20 첨부.
토큰/비밀번호/keystore 비노출 확인: Git 추적·이력과 리뷰 텍스트 검사 완료. 개인 이메일·JWT·토큰·비밀번호·키 위치 비노출. APK 내부 .env는 비밀 저장소가 아니므로 APK는 로컬 전용.
선택한 Challenge Mission과 증거(없으면 비워 둡니다):
트러블슈팅: 테스트/빌드 자동 생성 파일 충돌과 기존 개발 앱 서명 충돌을 원인·수정·재검증과 함께 기록.
```

## 직접 할 일

1. 이 가이드 순서대로 원본 노션에 **문구와 실제 사진·영상을 함께** 넣는다.
2. 결과표와 미검증 범위를 읽고 체크한다. 이해·스터디 참석은 본인의 상태에 맞게 표시한다.
3. 생성한 서명 키와 `android/key.properties`는 개인 보관함에 별도로 백업한다. 두 파일은 공개 공유하지 않는다. 키의 위치는 로컬 key.properties의 storeFile에서 확인할 수 있다.
4. APK는 개인 실습용이다. 내부에 TMDB token asset이 포함되므로 공개 업로드하지 않는다.
5. UMC 워크북 제출은 본인이 진행한다. 원본 노션 자동 입력·워크북 제출·스토어 출시는 진행하지 않았다.
