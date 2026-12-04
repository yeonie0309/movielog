# Infra 3주차 — 원본 검토와 검증 계획

경로: MakeUs → Infra → 레아의 워크북 → 3주차 본문.
개인 페이지: https://app.notion.com/p/makeus-challenge/acab57f4596b82e78f2f81530fbb92fa
Infra 공용 페이지: https://app.notion.com/p/makeus-challenge/3-ffbb57f4596b823f8de881523b2e1638
개인 페이지 제목은 읽기 당시 '새 페이지'였으나, 본문과 목차는 '장애를 견디는 시스템 만들기'였다. 제목·본문·체크 항목은 수정하지 않았다.

## 필수 미션

1. 병목 개선 후 재측정 표: 2주차(개선 전) / 3주차(개선 후)의 **꺾이는 RPS, 그때 p99, 그때 에러율**.
2. application 단에서 처리량을 더 늘릴 방안 검토.
3. CPU/Memory에 실제 부하를 주고 Auto Scaling 중 요청 성공 여부 검증.

## 본문 수행

- 정상 상태·가설·폭발 반경·중단 기준을 먼저 정의한다. 원문 수치와 가설은 예시이며 본인 실측으로 오인하지 않는다.
- CPU·메모리·이벤트 루프·DB Threads_connected/Threads_running·max_connections·Max_used_connections를 함께 분석한다.
- 앱 풀 크기를 명시하고 DB의 전체 연결 예산을 고려한다. connectTimeout은 연결 성립 시간이며 풀 대기 시간 제한이 아님을 구분한다.
- 회원 확인과 중복 확인 SELECT를 FK/UNIQUE 제약으로 대체하되 응답 계약·에러 코드·트랜잭션 전체 롤백을 유지한다.
- 원문의 '5회→2회'는 논리적 저장 흐름이다. TypeORM save의 생성 컬럼 reload SELECT 등 실제 SQL 왕복은 별도로 측정한다.
- 동일 조건에서 기본 풀 → 풀 확대 → 쿼리 개선을 비교한다. 실패·미전송을 분리하고 부하 발생기 병목도 기록한다.
- ASG CPU target 60%, 메모리 CWAgent mem_used_percent target 70%, max 3대, warmup 120초 설정을 검토한다.
- 실제 메모리 지표 수신과 알람 상태, ASG 활동, 새 타깃 healthy 전환, 요청 결과를 함께 남긴다.
- ELB health check와 grace 180초를 검토한다. DB 의존 readiness와 process liveness의 역할 차이를 설명한다.

## 선택 미션

실제 실험을 근거로 blameless 포스트모템 작성: 타임라인, 영향 범위·Error Budget, 다섯 번의 왜, 담당자·기한이 있는 액션 아이템, 회고. 임의 사용자 피해나 약속을 만들지 않는다. 제안 담당·기한은 제안임을 표시한다.

## 이전 결과에서 확인한 사실

Infra2 원시 vpc-load 파일에 p99가 있으므로 p95로 대체할 필요가 없다.
목표 200/400/600/800 RPS의 p99는 각각 49/65/226/1956ms.
당시 꺾임은 목표800 RPS, 201 처리량680.77 RPS, 실제 발사683.10 RPS, HTTP/전송 실패0건, 미전송4676건.
원문 예시의 '600 RPS·앱 풀 고갈'을 본인 결과로 확정하지 않는다. 당시 부하 발생기 미전송도 있어 같은 조건의 재현 비교와 추가 관측이 필요하다.

## 출발 상태와 보존

- main은 origin/main보다 9커밋 뒤처져 있었으며 main 자체를 수정하지 않았다.
- codex/infra-week-3 ← origin/codex/infra-week-2 (311310a).
- 기존 Infra1/2의 비공개 상태와 사진·원시 기록, PE 작업 브랜치를 보존한다.
- 새 비밀값은 week3/.local, 새 AWS 리소스는 별도 태그로 분리한다. 기존 리소스·SSM 파라미터는 덮어쓰지 않는다.
- 원본 Notion·UMC 제출은 수행하지 않는다. 탭 순서에 맞는 가이드와 실제 사진을 준비한다.

## 현재 상태

앱 구현·84개 테스트·실제 MySQL 계약 검증·세 단계 성능 비교 완료. CPU/메모리 각600초18,000건 성공·실패/미전송0, 실제알람에따른정상3대확인. 선택포스트모템작성완료. 최종자원정리와PR은STATUS.md및verification.json의실제상태를확인한다.
