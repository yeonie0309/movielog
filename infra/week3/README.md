# Infra 3주차 — 장애를 견디는 시스템 만들기

원본 요구사항은 [REQUIREMENTS.md](REQUIREMENTS.md), 실제 실행 조건은 [EXPERIMENT_PLAN.md](EXPERIMENT_PLAN.md)에 기록했다. 원본 Notion은 읽기만 수행한다.

## 앱 변경

- MovieRecordService의 회원 조회·평점 중복 조회·즐겨찾기 중복 조회를 FK/UNIQUE로 대체한다.
- 트랜잭션 manager로 두 저장을 처리하고 예외를 전파해 롤백을 유지한다. MySQL1452/1062 응답404/409는 유지한다.
- DB_POOL_LIMIT·DB_CONNECT_TIMEOUT_MS를 명시·검증한다. queueLimit0의 무제한 대기와 connectTimeout의 범위를 구분한다.
- DB readiness /health와 DB를 호출하지 않는 liveness /health/live를 구분한다. ALB는 /health/live를 검사한다.

## 검증 원칙

- SQL 단위 테스트 외에 실제 MySQL에서 SQL 문장 수·중복409·없는 회원404·두 번째 저장 실패 롤백을 검증한다.
- 실제 ORM은 저장2개 외에도 생성 컬럼 reload SELECT2개와 START/COMMIT을 사용한다. 전체 SQL이2개라고 주장하지 않는다.
- baseline/pool/optimized는 동일한 고정 앱2대에서 비교한다. 과거 Infra2와는 CPU 모드가 달라 직접적인 인과 비교를 하지 않는다.
- HTTP 실패와 발생기 미전송을 구분하고 p99를 p95로 대체하지 않는다. 발생기가 제한되면 서버 절대 최대 처리량을 확정하지 않는다.
- CPU와 메모리 실제 부하 및 확장 결과를 분리한다. max3, target60%/70%, warmup120초, ELB grace180초. 확장 실험은 pool15×3+관측3≤DB max60.
- 초기화는 승인된 ASG 앱 한 대에서 수행한다. 별도 초기화 EC2를 만들지 않는다. 모든 실습 자원은 폐기하고 태그 기준으로 재확인한다.

## 재현 도구

`cloud.py`: 기존 Infra1 수명주기 작업을 격리된 상태·SSM prefix·태그로 재사용한다. 스크립트 import는 클라우드를 변경하지 않는다.
`benchmark.py`: 단계별 배포→SQL 검증→고정 40초 부하→관측값 수집을 순차 수행한다.
`scaling-run.py`: 실제 정책·부하·알람·ASG 활동·타깃·HTTP 결과를 기록하고 관측된 안전 중단 시 부하를 종료한다.
`watchdog.py`: 승인 시간 내 삭제를 시작하는 로컬 종료 감시다. 완료 시 조기에 삭제하고 종료한다.
`report.py`: 원시 JSON에서 p99·실패율·처리량·관측 경계를 계산한다. HTML은 실제 데이터 뷰어이며 AWS 콘솔 화면으로 표시하지 않는다.

이미 정리된 자원을 재실행할 때는 기존 .local 상태를 재사용하지 않는다. .local의 비밀값·현재 계정 크레딧 잔액·승인 대화는 Git에 포함하지 않는다. 무료 플랜 전환이나 외부 공개를 하지 않는다.

## 참고

- [공식 부하 도구](https://github.com/UMC-11th-Workbook-Infra/zero-downtime-lab/tree/7377201431ee6477a35f447b6b1667385560167a)
- [AWS CPU Standard 모드](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-standard-mode-concepts.html)
- [AWS CPU Unlimited 모드](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-unlimited-mode.html)
- [EC2 target tracking](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-scaling-target-tracking.html)
- [CloudWatch Agent 메모리·차원 설정](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Agent-Configuration-File-Details.html)

## 완료 결과

- 백엔드 84개·인프라 설정 6개 검증 통과. 실제 MySQL에서 409/404·두 번째 저장 실패 롤백과 SQL 9→6개 감소를 확인했다.
- 동일 2대 조건의 17개 40초 단계 완료. RESULTS.md는 미전송과 ALB502를 포함한 전체 표를 보존한다. 발생기 한계가 있어 서버 최대 처리량을 확정하지 않는다.
- CPU/메모리 각 30 RPS·600초·18,000건 모두 성공, 실패/미전송 0건. 각 알람이 실제 정상 3대 확장을 일으킨 활동을 1건씩 확인했다. p99는 CPU 40ms·메모리 39ms다.
- keep-alive 보완 후 별도 800 RPS 재검증은 30,254건 성공·실패 0건. 이 결과와 앞선 풀 20개의 성능 비교 조건을 구분한다.
- 선택 포스트모템·실측 Error Budget 예시·원본 순서의 SUBMISSION_GUIDE.md·사진 첨부 위치표를 준비했다.
- 최종 AWS 인벤토리에서 실습 실행 자원과 전용 IAM/SSM/ECR/알람 모두 0개, 기본 VPC/서브넷 보존과 무료 플랜 유지를 확인했다. 과거 CloudWatch 지표는 AWS 보존 정책을 따른다.
