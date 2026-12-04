#!/usr/bin/env python3
"""Human-readable views of retained factual records; never console impersonations."""
from pathlib import Path
import html,json
H=Path(__file__).resolve().parent;E=H/'evidence'
style='body{font:18px -apple-system,sans-serif;background:#f4f7fb;color:#12223b;margin:35px}section{background:white;padding:25px;border-radius:15px;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:17px}td,th{padding:13px;border-bottom:1px solid #dce4ef;text-align:left}p,li{line-height:1.6}'
def page(title,body):return '<!doctype html><html lang="ko"><meta charset="utf-8"><title>'+title+'</title><style>'+style+'</style><h1>'+title+'</h1>'+body+'</html>'
if (E/'scaling-summary.json').exists():
 data=json.loads((E/'scaling-summary.json').read_text())
 rows=[]
 for mode,r in data.items():
  t=r['totals'];eligible=t['sent']+t['dropped'];bad=t['failure']+t['dropped'];allowed=eligible*.01
  rows.append((mode,eligible,t['success'],bad,round(allowed,2),round(100*bad/allowed,4) if allowed else None))
 body='<p>실제 로그·JSON을 근거로 작성한 회고 요약입니다. 전체 본문과 참고 문서는 POSTMORTEM.md입니다.</p><section><h2>실제 상황과 복구</h2><ul><li>신규 T4g CPU 크레딧0과 콜드 부팅 지연 → ELB 조기 교체</li><li>초기 실습 EC2/RDS/ALB/EBS 정리 완료:12월2일21:37 KST</li><li>사용자 동의 후 동일 Unlimited 조건 재개, 초기화 순서 수정</li><li>healthy2 확인 후 ELB grace180초·warmup120초 적용</li><li>DB와 무관한 /health/live, 풀15×최대3대=45로 연결 여유 확보</li></ul></section><section><h2>계측한 장애 주입 구간의 Error Budget 예시</h2><table><tr><th>실험</th><th>요청 슬롯</th><th>성공</th><th>실패+미전송</th><th>99% 목표 허용량</th><th>소진율</th></tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</table><p>각30RPS 실험 창의 학습용 계산입니다. 기존400RPS 정상 목표의 장기SLO 달성을 증명하지 않습니다. 초기 미계측 시간을 오류0으로 기록하지 않습니다.</p></section><section><h2>다음 조치 — 담당·기한은 제안</h2><p>이가연(확인 후 확정) · 다음 실습 전:부팅/크레딧/DB 준비를 사전 게이트로 확인.<br>추가 성능 실험 승인 시:발생기를 복수 워커로 분리하고 원시 지연 표본을 합쳐 재측정.<br>각 실습 종료 시:실행 자원0과 임시 권한·비밀값 정리를 확인.</p></section>'
 (E/'postmortem-report.html').write_text(page('사실 기반 Blameless 포스트모템',body))
 (E/'error-budget.json').write_text(json.dumps({'scope':'Learning example at 30RPS; not proof of original400RPS SLO','targetSuccessRatio':.99,'rows':[dict(zip(['mode','eligibleSlots','success','failurePlusDropped','allowedBad','budgetConsumedPercent'],r)) for r in rows]},indent=2)+'\n')
if (E/'final-inventory.json').exists():
 d=json.loads((E/'final-inventory.json').read_text());rows=[(k,len(v)) for k,v in d['remaining'].items()]
 body='<p>AWS API로 확인한 정리 결과 뷰어입니다. AWS 콘솔·터미널 원본 화면이 아닙니다.</p><section><p>확인 시각: '+d['checkedAt']+'<br>실습 실행 자원 모두 제거: '+str(d['allOwnedExecutionResourcesRemoved'])+'<br>무료 플랜 유지: '+str(d['freePlanMaintained'])+'<br>기본VPC/서브넷 보존 확인: '+str(d['defaultVpcAndSubnetsNotDeleted'])+'</p><table><tr><th>실습 소유 자원/권한</th><th>남은 개수</th></tr>'+''.join('<tr><td>'+html.escape(k)+'</td><td>'+str(v)+'</td></tr>' for k,v in rows)+'</table></section><p>이전 CloudWatch 측정 데이터는 AWS 보존 정책에 따라 남습니다. 수집 서버와 활성 실습 알람 등 실행 자원은 제거했습니다. 근거:final-inventory.json / cleanup.json</p>'
 (E/'cleanup-report.html').write_text(page('실습 자원·임시 권한 정리 확인',body))
