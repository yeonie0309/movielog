# Week 10 frontend — source requirements

Source: https://app.notion.com/p/makeus-challenge/10-f84b57f4596b837783a4017d869fe23e

Read on 2026-12-01. The original Notion page has not been edited.

## Required and Guided

- MovieLog display name, 1.0.0+1, non-com.example ID, matching Android namespace/MainActivity.
- INTERNET in main manifest; existing fonts, posters, .env assets work in release.
- flutter_launcher_icons and flutter_native_splash in dev_dependencies; use existing MovieLog logo.
- Native splash background #FAF9F5; separately configure Android 12+; distinguish native launch from W8 Flutter session screen.
- /my/about from My Page information icon; root navigator child with back to My Page.
- AppInfoService + AboutViewModel + package_info_plus runtime version; AppTextStyles, Manrope.
- Existing MovieLog logo and smaller official TMDB logo; exact TMDB attribution.
- Ignored .env with TMDB_ACCESS_TOKEN; do not disclose token, JWT, password, signing-key location or personal email in evidence/PR.
- Upload signing key outside repository; ignored android/key.properties; release must not use debug signing.
- flutter build apk --release, apksigner verification and upload-certificate SHA-256 comparison.
- Install actual release APK; record 12-step smoke test with success/failure/unverified and evidence.
- Deliver screenshots/video, actual CLI results, exact submission template, troubleshooting and PR link.

## Smoke test

1. App launch
2. Native splash → W8 Flutter session splash
3. Login or home shown
4. Successful login
5. Popular movies (maximum five)
6. Movie list/search
7. Movie detail
8. Favorite add/remove
9. My Page → My favorites
10. About version/TMDB attribution and back
11. Logout
12. Protected screen blocked

Also inspect accumulated features (forms/keyboard, navigation/back, async states/local preferences, ratings, pagination/session isolation) without claiming unperformed checks.

## Optional

- iOS unsigned release build + Xcode target settings + debug simulator: full Xcode and CocoaPods missing on this host. Do not claim successful iOS execution.
- Adaptive icon: foreground safe zone, before/after launcher captures if selected.
- Public store release, paid developer enrollment, cloud provisioning are not required or authorized by this task.
