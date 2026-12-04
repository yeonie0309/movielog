# 사진과 원시 증빙

AWS 콘솔 원본 사진과 실제 실행 JSON/로그를 표시한 **증빙 뷰어 사진**을 구분한다. 뷰어를 터미널·Postman·AWS 콘솔 원본 캡처로 표현하지 않는다. 모든 수치는 보존된 원시 실행 결과에서 계산했다.

| 사진 | 내용 | 원본 워크북 첨부 위치 |
|---|---|---|
| 01-asg-two-healthy.jpg | 실제 AWS 정상2대, max3 | Required CPU/Memory 공통 설정·미션 기록1 |
| 02-health-warmup.jpg | 실제 ELB/EC2 검사·grace180·warmup120 | Required CPU/Memory 공통 설정 |
| 03-baseline-results.jpg | 과거2주차와개선후3주차의Required전후표(뷰어) | Required 병목 개선 결과 표 바로 아래 |
| 04-pool-results.jpg | 풀20·기존 로직 표(뷰어) | 같은 위치,03다음 |
| 05-optimized-results.jpg | 풀20·조회 감소 표(뷰어), ALB실패1건도 표시 | 같은 위치,04다음 |
| 06-sql-contract-viewer.jpg | 실제 MySQL SQL9→6·409/404·롤백(뷰어) | application 개선 방안/미션 기록3 |
| 07-cpu-policy-console.jpg | 실제 CPU60% 정책 | Required CPU검증 불렛 아래 |
| 08-cpu-alarm-console.jpg | 실제 CPU 경보와 그래프 | 같은 위치,07다음 |
| 09-cpu-three-healthy-console.jpg | 실제 CPU확장 후 정상3대 | 같은 위치,08다음 |
| 10-cpu-result-viewer.jpg | CPU실험600초 HTTP결과·활동(뷰어) | 같은 위치,09다음 |
| 11-memory-policy-console.jpg | 실제 메모리70% 정책 | Required 메모리검증 불렛 아래 |
| 12-memory-alarm-console.jpg | 실제 mem_used_percent 경보·그래프 | 같은 위치,11다음 |
| 13-memory-three-healthy-console.jpg | 실제 메모리확장 후 정상3대 | 같은 위치,12다음 |
| 14-memory-result-viewer.jpg | 메모리600초 HTTP결과·활동(뷰어) | 같은 위치,13다음 |
| 15-postmortem-viewer.jpg | 사실 기반 포스트모템 요약 | Optional 포스트모템,전체 본문은POSTMORTEM.md |
| 16-tests-viewer.jpg | 실제84개 테스트·설정6개 로그(뷰어) | 미션 기록 검증 항목 |
| 17-cleanup-viewer.jpg | 삭제·태그/권한 확인(뷰어) | 미션 기록 마지막 |
| 18-pr.jpg | 실제 생성한PR | PR링크 아래 |

## 원시 자료

- vpc-{baseline,pool,optimized}-{RPS}.json: 동일2대 조건의 순차40초 단계. 최초5%초과 HTTP/전송 실패 이후 더 높은 단계는 실행하지 않는다.
- samples-{phase}-{instance}.json: 약2초간격 앱 호스트CPU·메모리, DB Threads_connected/running/Max_used_connections, 앱 지표. max_connections 메타데이터행 포함.
- mysql-contract-*.json: 실제 RDS 계약 검증. SQL 수는 START/COMMIT까지 포함한다.
- vpc-postfix-800.json: 연결 유지 보완 이후 풀15 최종 이미지의 별도 재검증. 앞선 풀20 비교에 섞지 않는다.
- vpc-{cpu,memory}-30.json: 각600초 실제 요청. summary와buckets는실행 원시 결과, 토큰은[REDACTED].
- snapshot-{cpu,memory}-*.json: 실제 알람/ASG 활동/타깃 상태의 시계열. 정책에 따라desired3으로바뀐것과healthy3을구분한다.
- cloudwatch-*.json: AWS에서읽은 실제CPU/메모리/DB지표. 대시보드 집계주기와 원시 요청 지연의 차이를 인정한다.
- alb-errors-investigation.json: ALB502와Target5xx비교. 정확한TCP원인까지확정하지 않는다.
- backend-tests-final.txt/config-tests.txt: 최종84개·설정6개 실행로그. 초기backend-tests.txt83개는추가HTTP테스트전기록이다.
- cleanup-initial-attempt.json:12월2일첫시도정리. 최종정리는cleanup.json·final-inventory.json과구분한다.
- 초기화/재설정의실패로그는준비과정기록이다. db-initialization-final.txt/reset-for-memory-final.txt가수정후정상실행이다.

`.local`의실제비밀값·무료크레딧잔액·로그인검증코드·사용자승인대화는Git과제출ZIP에서제외한다. 실제스터디출석사진은본인이추가한다. 블로그/Discord/UMC제출은실행하지않았다.

09/13은 같은 ASG의 정상 대수 표라 화면 구성이 비슷하다. 각각 08/10,12/14의 알람·시간·활동 기록과 함께 첨부해 CPU와 메모리 실험의 원인을 구분한다. screenshot-manifest.json은 각 파일의 저장 시각과 해시를 기록한다.
