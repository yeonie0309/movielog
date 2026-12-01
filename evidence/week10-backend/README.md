# 10주차 백엔드 증빙

원본 Notion에 첨부할 순서는 [제출 가이드](../../WEEK10_BACKEND_SUBMISSION_GUIDE.md)를 따른다. 자동으로 Notion에 업로드하거나 UMC 제출을 진행하지 않았다.

| 사진 | 내용 | 실제 워크북 위치 |
|---|---|---|
| 01-deployed-swagger.jpg | 실제 EC2 Swagger | 실습 인증 첫 번째 불렛 |
| 02-signup-login-auth.jpg | 가입201·로그인200·인증401/200 | 실습 인증 첫 번째 불렛 |
| 03-rating-favorite.jpg | 평점·즐겨찾기 등록/재조회 | 실습 인증 첫 번째 불렛 |
| 06-browser-cors.jpg | 브라우저가 실제 응답 6건 읽기 | 실습 인증 첫 번째 불렛 |
| 07-aws-rds-security.jpg | 비공개 RDS·보안 그룹·실제 TLS·CRUD 권한 | 실습 인증 두 번째 불렛 |
| 05-tests-analyze.jpg | 백엔드91·Flutter116·타입검사·analyze | 실습 인증 세 번째 불렛 |
| 08-aws-cleanup.jpg | AWS 실제 조회로 삭제 확인 | 실습 인증 세 번째 불렛 |
| 04-movie-records.jpg | 12/1 1차 사전 중복 검사 기록 | 과거 기록, 최종 증빙은 10 사용 |
| 10-rds-rollback.jpg | 실제 RDS 두 번째 쓰기 실패·전체 롤백·재시도 | Challenge Mission·미션 기록·추가 트러블슈팅 |
| 11-challenge-cleanup.jpg | 12/2 선택 미션 임시 리소스 삭제 확인 | 실습 인증 세 번째 불렛·미션 기록 |
| 09-github-pr.jpg | 실제 생성된 PR #24 | 미션 기록 PR 링크 아래 |
| 12-pr-challenge-updated.jpg | 선택 미션까지 반영된 최신 PR #24 | 미션 기록 PR 링크 아래, 09 대신 사용 |

01은 실제 서버 Swagger이며 06은 실제 브라우저 네트워크 검증 페이지다. 나머지는 실제 API 응답·CLI 실행 기록을 읽는 **증빙 뷰어의 브라우저 캡처**다. 터미널 앱·AWS Console·Postman 데스크톱 캡처로 표시하지 않는다. 실행 원문은 함께 제공하는 txt/json에서 확인할 수 있다.

`http-verification.json`은 실제 EC2+RDS HTTP 요청 18건의 응답이다. 토큰은 REDACTED로 바꿨다. `browser-cors-result.json`은 브라우저가 실제로 읽은 응답 6건이며 저장된 HTTP 기록을 재생한 것이 아니다. 이 브라우저 검증 페이지는 Flutter 앱 UI와 구분한다.

RDS TLS의 실제 cipher와 앱 계정 권한은 `rds-tls-and-grants.json`, 실제 리소스 설정은 `aws-configuration.json`, 최종 삭제 확인은 `cleanup-verification.json`에 있다. 실제 부과 비용은 AWS 반영 지연으로 확정하지 않았다.

12월 1일 1차 검증은 중복 사전 검사까지였다. 12월 2일 추가 승인 후 실제 RDS에서 두 번째 INSERT를 실패시켜 롤백·재시도·중복 요청까지 검증했다. 최종 근거는 `10-rds-rollback.jpg`와 `challenge-20261202/rollback-verification.json`이며 기존 04 사진은 1차 기록으로만 보관한다.

실습 당시 API는 `http://13.211.252.113:3000/v8`, Swagger는 `/swagger-ui`였다. 사용자 승인에 따라 검증 후 모든 전용 AWS 리소스를 삭제하여 현재 주소는 API를 제공하지 않는다.

추가 선택 미션의 임시 API는 `http://15.134.230.181:3000/v8`였다. 실제 RDS에서 기본 HTTP 18건과 추가 검증 7건을 통과했고 2026-12-02 00:34 KST 기준 전용 리소스 잔여 0건을 확인했다. 임시 트리거와 관리자 비밀 파일도 제거했다. 추가 실습의 API 역시 삭제 후 운영되지 않는다.

AWS 공식 요금표 조회: Sydney Linux t4g.micro US$0.0106/h, MySQL db.t4g.micro Single-AZ US$0.025/h. 스토리지·공인 IPv4·전송·세금·크레딧 적용은 별도다. [EC2 요금](https://aws.amazon.com/ec2/pricing/on-demand/), [RDS 요금](https://aws.amazon.com/rds/mysql/pricing/), [IPv4 요금](https://aws.amazon.com/vpc/pricing/).
