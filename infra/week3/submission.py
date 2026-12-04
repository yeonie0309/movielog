#!/usr/bin/env python3
"""Build the personal-workbook guide in the observed source tab order."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent;E=HERE/'evidence'
measure=json.loads((E/'measurement-summary.json').read_text())
scaling=json.loads((E/'scaling-summary.json').read_text()) if (E/'scaling-summary.json').exists() else {}
r=measure['inflections']['optimized']['row']
pr=json.loads((E/'verification.json').read_text()).get('pullRequestUrl','PR 생성 후 기입') if (E/'verification.json').exists() else 'PR 생성 후 기입'

def scale(mode):
 v=scaling.get(mode)
 if not v:return mode+' 실제 검증 진행 중 — 완료로 체크하지 않음'
 t=v['totals'];return f"{mode}: 정상3대={v['expandedToThreeHealthy']}, 전송{t['sent']:,}/성공{t['success']:,}/실패{t['failure']:,}, 미전송{t['dropped']:,}, p99{v['p99Ms']}ms, 알람 기반 확장 활동{len(v['alarmDrivenActivities'])}건"
text=f'''# 원본 Notion 작성 가이드 — Infra 3주차

원본 경로: MakeUs → Infra → 레아의 워크북 → 3주차 본문(읽기 당시 제목 '새 페이지'). 다른 팀/공용 페이지에 작성하지 않는다. 노션·UMC 제출은 사용자 본인이 진행한다.
PR: {pr}

## 1. 학습목표

본문을 읽고 본인이 설명 가능한 항목만 체크한다. 구현·테스트 통과가 개념 이해의 자동 인증은 아니다. 카오스 엔지니어링의 가설/정상 상태/폭발 반경, 병목 분석, CPU·메모리 자동 확장, 포스트모템을 설명해 본 뒤 체크한다.

## 2. 워크북 본문

원문 코드를 삭제하거나 수정하지 않는다. 자신의 실제 결과는 아래 미션 기록/트러블슈팅에 작성한다. 원문의600RPS 등 예시 수치는 본인 실험값이 아니다. maxQueryExecutionTime/풀 대기/실제 SQL 수의 해석은 DATABASE_POOL_NOTES.md 참고.

## 3. 📸 스터디 인증샷

실제 스터디 참여 사진을 직접 첨부한다. AWS 화면이나 실행 결과 사진으로 출석 사진을 대체하지 않는다. 실험 증거는 아래 미션 불렛 밑에 넣는다.

## 4. 🎯 핵심 키워드

기존 세 불렛/탭의 이름을 유지하고 각각 아래 내용을 넣는다.

### 카오스 엔지니어링

카오스 엔지니어링은 정상 상태를 정의한 뒤 제한된 장애를 의도적으로 주입해 시스템의 회복성과 가용성에 대한 가설을 검증하는 방법이다. 정상 상태는 요청 성공률·지연·정상 타깃 수처럼 관측 가능한 값으로 표현한다. 폭발 반경은 장애가 영향을 줄 수 있는 대상과 범위이며, 폐기용 서버와 합성 데이터로 제한할 수 있다. 중단 조건과 자동 종료 시간을 정한 뒤 장애 주입·관측·복구를 수행한다. 가설이 틀린 결과도 시스템의 숨은 제약을 찾은 유효한 실험 결과다.

예시: 정상 앱2대를 확인하고 CPU 또는 메모리에 부하를 주어, 정책에 따라 정상 타깃이3대로 늘어나는 동안 실제 저장 요청이 실패하는지 관찰한다. 원하는 용량3이라는 설정값과 실제 healthy3이라는 결과는 구분한다.

### Auto Scaling

Auto Scaling은 수요 또는 시스템 지표에 따라 서버 대수를 자동으로 조절하는 기능이다. Target Tracking은 평균 CPU60%처럼 목표를 정하고 실제 지표가 이를 넘으면 용량을 조정한다. 메모리는 EC2 기본 지표가 아니므로 CloudWatch Agent로 mem_used_percent를 수집하고 AutoScalingGroupName 차원으로 집계해야 한다. 워밍업은 새 서버가 준비되는 동안의 조정 판단을 돕고, 상태 검사 유예는 시작 직후 검사 실패로 인한 조기 교체를 줄인다.

서버 확장은 DB 연결 수도 늘린다. 실측 max_connections60에 대해 풀20×3대는 관리 여유가 없으므로 확장 실험은 풀15×3대=45로 제한했다. ALB의 /health/live는 프로세스 생존, /health는 DB readiness 확인으로 역할을 구분한다. CPU 크레딧은 서버의 버스트 성능 단위이고, AWS 무료 크레딧 잔액과는 다른 개념이다.

### 포스트모템

포스트모템은 장애나 실험 이후 타임라인·영향·원인·조치·후속 과제를 정리하는 기록이다. Blameless 포스트모템은 특정 개인에게 책임을 돌리는 대신 당시의 정보·전제·시스템 구조가 어떤 결과를 만들었는지 분석한다. 사실과 추정, 측정한 영향과 미측정 구간을 구분하며 액션 아이템에는 담당자·기한·검증 방법을 제시한다. Error Budget은 SLO가 허용한 실패/지연 범위이므로 실제 요청 표본 없이 임의로 소진량을 계산하지 않는다.

예시: CPU 크레딧 부족·콜드 부팅·ELB 조기 교체 문제를 실제 로그로 정리하고, 사전 준비 상태 확인과 liveness/readiness 분리 같은 재발 방지 조치를 기록한다. 담당자·기한은 본인이 동의하기 전에는 제안으로 표시한다.

참고: README.md의 AWS 공식 문서와 POSTMORTEM.md 참고 링크를 함께 첨부한다.

## 5. 📢 학습 후기

아래는 사실 기반 초안이다. 본인의 이해와 느낌에 맞게 수정해서 작성한다.

처리량을 높이려면 풀 크기만 늘리는 것이 아니라 애플리케이션의 조회 수, DB 연결 예산, 부하 발생기의 한계를 함께 확인해야 한다는 점을 정리했다. 회원·중복 사전 조회3개를 줄인 뒤에도 FK·UNIQUE·트랜잭션이 데이터 무결성을 지키는지 실제 MySQL에서 검증했다. ORM의 논리적 저장2회와 실제 SQL 문장 수는 같지 않았고, 생성 컬럼을 다시 읽는 조회와 트랜잭션 제어까지 포함해9개에서6개로 줄었다.

성능 표에서는 HTTP 실패와 미전송을 구분했다. 부하 발생기가 요청을 충분히 보내지 못한 구간을 서버의 절대 처리 한계로 단정할 수 없었다. 또한 같은 t4g.micro라도 CPU 크레딧과 초기화 순서가 다르면 부팅과 측정 조건이 달라질 수 있었다. CPU/메모리 지표, 실제 알람, 확장 활동, healthy 타깃 수, 요청 결과를 함께 보고 판단하는 과정이 필요했다.

아직 더 확인하고 싶은 부분은 발생기를 복수 워커로 분리한 재측정과 충분한 반복 실험이다. 단일 회차의 작은 차이를 일반적인 성능 개선으로 확정하지 않으려 한다.

## 6. 🔥 미션 — Required Mission

### 첫 번째 불렛: 병목 개선 후 재측정 결과

원본의2주차/3주차 표를 아래 값으로 채운다.

| 항목 | 2주차(개선 전, 과거 기록) | 3주차(개선 후) |
|---|---:|---:|
| 꺾이는 목표 RPS | 800 | {r['targetRps']} |
| 그때 p99 | 1956ms | {r['p99Ms']}ms |
| 그때 HTTP·전송 에러율 | 0% | {r['errorPercent']:.5f}% |

표 아래 설명:
과거2주차는 Standard 모드, 이번 재개 실험은 Unlimited이므로 두 수치 차이 전체를 코드 효과로 해석하지 않았다. 이번에는 같은 앱2대·부하1대·RDS에서 기존 로직/풀 확대/조회 제거를 별도로 비교했다. 꺾임은 p99≥1초 또는 성공 처리량이 목표90% 미만인 첫 관측 지점을 뜻한다. 개선 후 {r['targetRps']}RPS의 실제 성공 처리량은 {r['throughputRps']:.2f}RPS이며, 미전송{r['totals']['dropped']:,}건이 있어 서버 단독의 최대 처리량을 증명한 값은 아니다. 전체 표의 optimized800에는 ALB502 1건도 포함했다. 이를 삭제하거나 실패0이라고 작성하지 않는다.

바로 아래 사진: 03-baseline-results.jpg → 04-pool-results.jpg → 05-optimized-results.jpg. 사진은 실제 원시 결과를 계산한 뷰어이며 AWS 콘솔 원본 사진과 구분한다.

동일800RPS 비교에서는 기존 p994656ms → 풀 확대1578ms → 조회 제거154ms였다. SQL은9개→6개로 줄었고, HTTP 연결 유지 보완 후 별도 재검증에서는30,254건 성공/실패0건·p99408ms를 기록했다. 이 후속 검증은 풀15 및 최종 이미지라 앞선 풀20 비교 표에 섞지 않는다.

### 두 번째 불렛: application 단에서 처리량을 더 늘릴 방안

- 프로파일링으로 이벤트 루프·직렬화·ORM 생성 컬럼 reload 비용을 확인한다. 응답의 생성 시각 계약을 유지하면서 명시적 INSERT 등 대안을 검토한다.
- 풀은 앱 대수와 DB max_connections, 관리/관측 연결 여유를 함께 계산한다. connectTimeout은 풀 대기 제한이 아니므로 대기열 상한·요청 deadline·부하 차단을 별도로 설계한다.
- 발생기 CPU와 미전송이 한계라면 멀티워커로 부하 발생을 분리한다. 개별 지연 표본을 합쳐 p99를 계산하고, 워커별 p99의 평균을 사용하지 않는다.
- ALB와 앱의 연결 유지 시간을 맞춘다. 최종 이미지는 keepAlive65초/headers66초로 ALB idle60초보다 길게 설정했다. ALB502의 정확한 TCP 원인까지 확정한 것은 아니다.

사진: 06-sql-contract-viewer.jpg. 관련 원시 자료 mysql-contract-*.json과 DATABASE_POOL_NOTES.md도 링크한다.

### 세 번째 불렛: CPU/Memory 부하 중 Auto Scaling 요청 성공 확인

{scale('cpu')}
{scale('memory')}

조건: 새 실습 전용 앱2대→최대3대, CPU60%/메모리70%, warmup120초, ELB grace180초, 앱별 풀15. 각 실험은 실제 POST /movie-records를30RPS로600초 유지했다. 정상3대가 확인되면 제한된 부하 주입을 멈추고 요청 관측을 계속했다. 단일 실험 결과를 모든 장애에 대한 무중단 보장으로 일반화하지 않는다.

CPU 불렛 아래: 07-cpu-policy-console.jpg → 08-cpu-alarm-console.jpg → 09-cpu-three-healthy-console.jpg → 10-cpu-result-viewer.jpg.
메모리 불렛 아래: 11-memory-policy-console.jpg → 12-memory-alarm-console.jpg → 13-memory-three-healthy-console.jpg → 14-memory-result-viewer.jpg.
공통 설정 증거: 01-asg-two-healthy.jpg, 02-health-warmup.jpg.

실제 실행을 기술 완료로 체크할 수 있는지는 verification.json의 결과를 확인한다. 본인이 설명할 수 있다는 항목과 출석 항목은 직접 확인한다.

## 7. 🔥 미션 — Optional Mission

포스트모템 불렛 아래 POSTMORTEM.md의 전체 내용을 복사한다. 타임라인, 영향/Error Budget,다섯 번의 왜, 적용 조치, 담당자·기한이 있는 제안 액션, 회고, 공식 레퍼런스를 모두 유지한다. 실측하지 않은 장애 시간을 임의로 채우지 않는다.

사진: 15-postmortem-viewer.jpg. 본문 원문과 실제 초기화/삭제 로그를 함께 링크한다.

## 8. 💪 미션 기록

구현 과정과 판단을 아래 순서로 적는다.

1. 정상 상태를 healthy2와 실제 API 성공으로 확인했다. 실습은 새 AWS 자원과 합성 데이터로 제한하고 시간 상한·중단 기준·정리 방법을 정했다.
2. 원문 예시 수치를 가져오지 않고 기존2주차 원시 p99와 이번 동일 조건 비교를 분리했다.
3. DB 풀10→20, 사전 조회3개 제거를 단계별로 측정했다. 실제 MySQL에서 중복409·없는 회원404·두 번째 저장 실패 롤백을 검증했다. SQL은 전체9→6개였다.
4. 높은 부하에서 미전송과 ALB502를 구분했다. 후속으로 서버 연결 유지 시간을 보완하고84개 테스트와 별도 실제 부하 재검증을 통과했다. 원시 실패는 지우지 않았다.
5. 확장 단계는 풀15로 연결 예산을 줄였다. CPU와 메모리 정책을 따로 실험해 알람·활동·새 타깃 healthy·실제 요청 결과를 함께 확인했다.
6. 실패한 초기 실험과 복구 과정을 포스트모템으로 남기고, 실험 후 자원·임시 권한·비밀값을 정리했다. CloudWatch 과거 지표는 AWS 보존 정책에 따라 남으며 수집 서버·활성 알람 등 실행 자원과 구분한다.

각 항목 바로 아래 대응 사진을 넣는다:1→01/02,2→03/04/05,3→06,4→16-tests-viewer.jpg,5→CPU/메모리 사진,6→17-cleanup-viewer.jpg.
PR 링크: {pr}

## 9. 제출·선택 공유

UMC 제출은 직접 진행한다. 블로그·Discord 공유는 선택이며 자동으로 게시하지 않았다. 실제 출석 사진과 개념 설명 가능 여부를 확인한 뒤 제출한다.

## 10. ⚡ 트러블슈팅 — 이슈 No.1

이슈: 새 실습 앱이 초기화 중 healthy가 되지 않고 ELB 상태 검사로 교체됐다.
문제: 신규 T4g Standard의 CPU 크레딧이0에 가까웠고, 패키지 설치·이미지 pull·DB 계정 준비가 grace180초보다 길어졌다. 재개 과정에서는 cloud-init 완료와 DB 계정 생성이 서로 기다리는 초기화 순서 문제도 발견했다.
해결: 사용자 동의 후 실습 서버를 Unlimited로 맞췄다. Docker 준비 후 기존 앱 서버에서 DB를 먼저 초기화하고, healthy2 확인 후 EC2 검사에서 ELB 검사로 복원했다. ALB는 /health/live로 프로세스 생존을 확인하고 /health의 DB readiness와 구분했다. 초기화 환경 파일은 EXIT trap으로 제거했다.
참고레퍼런스:
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-standard-mode-concepts.html
- https://docs.aws.amazon.com/autoscaling/ec2/userguide/health-check-grace-period.html
- POSTMORTEM.md 및 실제 초기화/삭제 JSON

## 11. ⚡ 트러블슈팅 — 이슈 No.2

이슈: 높은 부하의 원시 결과에 드문 서버 계열 실패가 잡혔다.
문제: CloudWatch의 ALB502가 pool1200과optimized800의 각1건에 대응했고 Target5XX 지표는 없었다. 앱 keep-alive가 ALB idle보다 짧은 구성을 확인했지만 패킷/접속 로그가 없어 정확한 TCP 원인을 확정하지 않았다.
해결: 오류를 결과에서 제외하지 않았다. AWS 권고에 따라 최종 서버 keepAlive65초/headers66초를 ALB idle60초보다 길게 맞췄다. 유휴6.2초 후 같은 연결 재사용 테스트를 포함한84개 테스트가 통과했다. 별도800RPS 재검증은30,254건 성공/실패0건이었으며, 단일 재검증을 원인 확정이나 장기 무오류 보장으로 일반화하지 않았다.
참고레퍼런스:
- https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-troubleshooting.html
- alb-errors-investigation.json, vpc-postfix-800.json, backend-tests-final.txt

## 직접 해야 할 부분

실제 스터디 출석 사진 첨부 → 위 순서에 맞춰 본문·사진 입력 → 개념 이해/설명 가능 항목 직접 판단 → UMC 제출. 원본 Notion과 제출 버튼은 에이전트가 수정·클릭하지 않았다.
'''
(HERE/'SUBMISSION_GUIDE.md').write_text(text)
print('Workbook-order submission guide generated; unfinished sections are explicitly marked.')
