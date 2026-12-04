# Blameless 포스트모템 — 초기화 지연과 조기 타깃 교체

## 요약

새로 만든 폐기용 실습의 초기화 단계에서 앱 타깃이 정상 상태가 되지 않았다. Standard 모드 CPUCreditBalance가0에 가까웠고, 패키지 설치가 ELB grace180초보다 길어 한 노드가 교체됐다. 실제 사용자 환경이 아닌 합성 데이터 전용 실습이었다. 원인을 개인의 실수로 단정하지 않고, 콜드 부팅·상태 검사·크레딧 전제와 실험 설계의 상호작용으로 분석했다.

## 타임라인 (한국 표준시)

| 시각 | 사건 | 관측/근거 |
|---|---|---|
| 12월2일 21:23경 | 최초 앱의 CPU 제한 징후 | CloudWatch CPUCreditBalance0/0.0001335, CPU 약7~13%. 설치 완료 전 Docker inactive |
| 12월2일 21:27~21:29 | 타깃 healthy0·노드 교체 확인 | snapshot-initializing/startup-credit-limit.json, ASG Unhealthy→Terminating |
| 12월2일 21:37:01 | 첫 실습 리소스 정리 완료 | cleanup-initial-attempt.json: EC2/RDS/ALB/EBS0 |
| 12월4일 | 무료 플랜·추가 설정 동의 확인 후 재개 | 민감한 계정 잔액·승인 기록은 Git에 포함하지 않음 |
| 12월4일 22:37~22:38 | 초기화 순서 수정, DB 스키마3개·readiness 통과 | db-initialization-final.txt |
| 12월4일 22:38:31 | 실제 MySQL 계약 검증 | mysql-contract-optimized.json:409/404/두 번째 저장 실패 롤백 통과 |
| 12월4일 22:38:55 | 두 타깃 healthy 후 ELB 검사 복원 | snapshot-ready-elb.json:healthy2, grace180, warmup120 |

부하 실험·CPU/메모리 확장 타임라인은 각각 RESULTS.md와 SCALING_RESULTS.md 및 원시 snapshot 파일을 따른다. 측정 시각을 이 초기화 사고와 섞지 않는다.

## 영향

- 영향 대상: 이번에 만든 실습 환경. 운영 사용자·기존 프로젝트 DB에 대한 영향은 확인되지 않았다.
- 할 수 없었던 작업: 초기화 중 해당 실습 API의 정상 사용 및 본 부하 측정 시작.
- 지속 시간: 첫 정상 타깃이 없던 전체 구간을 정밀한 HTTP 연속 표본으로 측정하지 않아 정확한 장애 분수는 산정하지 않았다.
- Error Budget: 이 초기화 구간에는 SLO 측정용 부하가 시작되지 않았으므로 미측정 시간을0% 오류로 기록하지 않는다. 부하 구간의 failure/sent와 지연 목표 위반은 원시 결과로 별도 계산한다.
- 운 좋았던 점: 새 실습 격리 환경이었고 운영 데이터·사용자가 없었다. 이를 실서비스 무영향 보장으로 일반화하지 않는다.

## 다섯 번의 왜

1. 왜 정상 타깃이 확보되지 않았는가? 앱이 준비되기 전에 ELB 검사에서 실패했다.
2. 왜 준비가 grace180초를 넘었는가? 콜드 부팅에서 Docker·CloudWatch Agent 설치와 이미지 pull, DB 계정 준비를 수행했다.
3. 왜 설치가 예상보다 오래 걸렸는가? Standard 모드의 신규 T4g에 CPU 크레딧이0에 가까워 CPU 사용이 제한됐다. CPUCreditBalance 실측으로 확인했으며 모든 지연이 이 원인 하나 때문이라고 단정하지 않는다.
4. 왜 부팅 지연이 교체로 이어졌는가? 정상 초기화 시점이 검증되기 전에 ELB 기반 교체를 활성화했고, 고정 grace 값을 실제 부팅시간보다 먼저 정했다.
5. 왜 초기에 발견하지 못했는가? 실험 계획이 워크북 예시의 워밍업/유예값과 과거 환경을 전제로 했으며, 신규 서버의 크레딧·초기화 의존성 검증을 별도 사전 단계로 분리하지 않았다.

재개 중에는 cloud-init 완료가 DB 계정 생성과 서로 기다리는 순서도 발견했다. Docker와 스크립트 준비까지만 기다린 뒤 DB를 먼저 초기화하는 방식으로 바꿨다. 이는 크레딧 문제와 별개의 초기화 의존성 문제다.

## 적용한 조치

- 무료 플랜을 유지한 채 사용자 승인으로 실습 서버의 CPU Unlimited를 적용하고, 비교의 세 단계에서 동일 조건으로 맞췄다.
- 초기에는 EC2 상태 검사로 부팅을 기다린 뒤 두 healthy 타깃을 확인하고 ELB·grace180초로 복원했다.
- ALB는 DB를 호출하지 않는 /health/live를 검사한다. /health는 DB readiness 진단으로 유지한다.
- 앱 서버 한 대에서 초기화하며 추가 초기화 EC2는 만들지 않는다. 관리자 환경 파일은 EXIT trap으로 제거한다.
- 실습 자원·비밀값은 주차별로 격리하고, 시간 상한 내 삭제 감시와 삭제 후 태그 검증을 적용했다.

## 액션 아이템 — 제안, 개인 일정 확정 아님

| 조치 | 제안 담당 | 제안 기한 | 확인 방법 |
|---|---|---|---|
| 부팅 시간·CPU 크레딧·DB 준비를 사전 확인 단계로 고정 | 이가연(확인 후 확정) | 다음 클라우드 실습 시작 전 | 두 healthy 타깃·초기화 로그·credit mode 증빙 |
| 반복 설치를 줄이는 사전 준비 이미지 검토 | 이가연(확인 후 확정) | 다음 워크북 배포 설계 시 | 보안 업데이트 방식과 boot time 비교 |
| 발생기 미전송이 있는 구간의 멀티워커 재측정 설계 | 이가연(확인 후 확정) | 추가 성능 실험 승인 시 | 원시 지연 표본 합산과 발생기 CPU·전송률 비교 |
| 실험 완료 시 자원0·SSM/IAM/ECR 제거 확인을 필수화 | 이가연(확인 후 확정) | 매 실습 종료 시 | cleanup.json과 inventory 검증 |

## 회고

- 잘한 점: 제한된 폐기용 환경에서 가설을 시험했고, 정상 측정에 들어가기 전 실제 크레딧·ASG 상태를 확인했다. 실패 기록과 삭제 증빙도 보존했다.
- 다음에 바꿀 점: 정상 상태 확보를 첫 게이트로 두고, 서버 종류만 같으면 성능 조건도 같다는 전제를 버린다. 상태 검사·부팅 의존성을 먼저 검증한다.

## 참고

- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-standard-mode-concepts.html
- https://docs.aws.amazon.com/autoscaling/ec2/userguide/health-check-grace-period.html
- https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html

## 계측한 확장 실험과 Error Budget

| 실험 | 요청 구간(KST) | 성공/전송 | 실패/미전송 | p99 | 알람에 따른 정상3대 |
|---|---|---|---|---|---|
| cpu | 2026-12-04T23:01:56.943000+09:00 ~ 2026-12-04T23:11:56.959000+09:00 | 18,000/18,000 | 0/0 | 40ms | True |
| memory | 2026-12-04T23:15:46.072000+09:00 ~ 2026-12-04T23:25:46.082000+09:00 | 18,000/18,000 | 0/0 | 39ms | True |

기존 Infra2 SLO의99% 성공 목표를 참고해 이번30RPS 계측 창만 학습용으로 계산하면, 각18,000요청 슬롯의 허용 실패량은180건이다. 실제 실패+미전송은각0건이므로 소진율은0/180=0%이다. 합계36,000요청 슬롯의 허용량360건에 대해서도 실제0건이다. 원시파일의 slow(1초초과)도각0건이었다.

이는30RPS의 두 단기 장애 주입 창에 대한 계산이며, 원래 정상 목표400RPS의 장기SLO 달성을 증명하지 않는다. 초기화 중 미계측 시간이나 고부하 한계 탐색의 실패를 이 계산에 숨겨 포함하거나0으로 바꾸지 않는다. 과부하 실패와 ALB502는 RESULTS.md의 원시 표에 그대로 보존했다.

CPU는CPUUtilization60%알람, 메모리는CWAgent mem_used_percent70%알람에 따른 Successful 확장 활동을각1건 확인했다. 수동으로desired3만 설정한 결과가 아니다. 근거는scaling-summary.json, vpc-cpu-30.json, vpc-memory-30.json, snapshot-{cpu,memory}-*.json이다.
