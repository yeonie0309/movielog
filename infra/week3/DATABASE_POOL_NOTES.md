# 풀과 SQL 수 해석

- 기본 mysql2 풀10을 DB_POOL_LIMIT으로 명시했다. 풀 확대 비교20, 오토스케일링15다.
- connectTimeout5000ms는 새 DB 연결을 성립시키는 시간이다. 풀의 빈 연결을 기다리는 시간이나 SQL 수행 전체를5초로 자르는 설정이 아니다.
- queueLimit0은 무제한 대기열이다. 실험에서는 기존 조건을 유지했으며 운영 환경의 안전한 backpressure 구현을 완료했다고 주장하지 않는다.
- 워크북 예시의 maxQueryExecutionTime5000은 단독으로 SQL 취소를 보장하지 않는다. 설치된 TypeORM1.1.1 MysqlQueryRunner는 enableQueryTimeout과 함께 활성화됐을 때만 mysql2 query timeout payload를 사용한다. 단독 속성은 느린 쿼리 로그 판단에도 쓰인다. 본 실험에서 이 옵션으로 SQL timeout을 구현했다고 주장하지 않는다.
- 원시 SQL·파라미터가 비밀번호/회원 정보를 로그에 남길 수 있으므로, 느린 쿼리 관측을 추가할 때는 마스킹을 먼저 설계한다.
- 풀 한도를 늘리면 대기와 동시 DB 부하가 함께 변한다. 실제 Threads_connected, Threads_running, Max_used_connections를 보고 판단한다.
- 실제 DB max_connections60. 앱3대×풀15=45, 관측/관리용10개를 예약해도55≤60. 기본 풀20을 그대로3대로 늘리면60개가 되어 관리·관측 여유가 없다.
- 실제 successful create의 TypeORM SQL: 기존 트랜잭션 제어2+읽기5+쓰기2=9 → 개선 제어2+읽기2+쓰기2=6. 읽기2는 save가 생성된 시각을 응답에 반영하려고 reload하는 쿼리다.
- 회원·중복 사전 조회3개를 제거하되 FK/UNIQUE와 하나의 트랜잭션을 유지한다. 두 번째 저장이 실패하면 첫 번째 평점 저장도 롤백되며 실제 MySQL 계약 검증으로 확인했다.

근거: mysql-contract-baseline.json, mysql-contract-optimized.json, 설치된 typeorm/driver/mysql/MysqlQueryRunner.js, source service와 실제 부하/관측 JSON.

## HTTP 연결 유지 후속 조치

- 비교 실험의 pool1200/optimized800 구간에 ALB502가 각1건 관측됐고, 같은 시각 Target5XX 지표는 없었다. ALB 계층 오류임은 지표로 확인했으나 패킷/접속 로그가 없어 정확한 TCP 종료 원인은 확정하지 않았다.
- AWS 권고에 따라 최종 앱 서버의 keepAliveTimeout65초·headersTimeout66초를 ALB idle60초보다 길게 맞췄다. HTTP 유휴6.2초 후 실제 같은 연결이 재사용되는 테스트를 추가했고 전체84개 테스트가 통과했다.
- 이 변경은 성능 비교 후 적용했다. 기존 비교 JSON은 수정하지 않는다. 후속 CPU/메모리 확장 실험은 최종 이미지와 풀15로 수행한다.
- 참고: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html
