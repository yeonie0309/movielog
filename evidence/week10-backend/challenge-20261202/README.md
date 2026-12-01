# 실제 RDS 선택 미션 추가 검증 — 2026-12-02

동일한 NestJS 빌드를 새 EC2와 비공개 RDS MySQL 8.4.7에 배포했다. 기본 HTTP 흐름 18건과 추가 롤백·재시도·중복 검증 7건을 통과했다. 기존 9주차 메모리 DB 롤백 검증을 실제 배포 DB에서도 재현했다.

| 단계 | HTTP | 대상 평점 | 대상 즐겨찾기 |
|---|---|---|---|
| 검증 전 | — | 0 | 0 |
| 첫 평점 INSERT 이후 두 번째 즐겨찾기 INSERT 실패 | 500 | 0 | 0 |
| 임시 트리거 제거 후 같은 요청 재시도 | 201 | 1 | 1 |
| 성공 후 중복 요청 | 409 | 1 | 1 |

임시 BEFORE INSERT 트리거는 전용 테스트 회원과 영화 한 건에만 적용했다. 같은 트랜잭션 안에서 평점이 보일 때만 즐겨찾기 INSERT에 SIGNAL을 발생시켜 첫 INSERT 이전 사전 검사 실패와 구분했다. HTTP 500 이후 MySQL 직접 조회와 API 후속 조회에서 해당 데이터가 모두 없음을 확인했다.

`rollback-verification.json`에 트리거 조건, 단계별 실제 SELECT 결과, 실제 HTTP 응답과 제거된 트리거 개수 0건을 저장했다. JWT·비밀번호·DB endpoint는 제외했다. 트리거는 검증용이며 애플리케이션 코드나 상시 스키마에 포함하지 않았다.

- `backend-test.txt`: 기존 메모리 DB 롤백 테스트를 포함한 백엔드 91개 통과
- `http-verification.json`: 이번 임시 EC2/RDS HTTP 총 25건
- `rollback-verification.json`: 추가 선택 미션 7건과 단계별 실제 MySQL 조회
- `secret-check.json`: 실제 비밀값과 비공개 DB endpoint 비노출 확인
- `cleanup-verification.json`: 이번 전용 리소스 잔여 0건
- `../10-rds-rollback.jpg`: 실제 응답·DB 조회 기록의 증빙 뷰어 캡처
- `../11-challenge-cleanup.jpg`: 실제 AWS 조회 결과의 증빙 뷰어 캡처

사용자 승인에 따라 트리거·서버 임시 관리자 비밀 파일·EC2·RDS·관련 리소스와 로컬 임시 자격 증명을 모두 정리했다. 검증 당시 URL은 현재 운영되지 않는다. 실제 청구액은 AWS 반영 지연이 있으므로 여기서 확정하지 않는다.
