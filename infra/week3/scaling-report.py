#!/usr/bin/env python3
from datetime import datetime,timezone,timedelta
import html,json
from pathlib import Path

HERE=Path(__file__).resolve().parent;E=HERE/'evidence';KST=timezone(timedelta(hours=9))
result={}
for mode in ['cpu','memory']:
 p=E/f'vpc-{mode}-30.json'
 if not p.exists():continue
 run=json.loads(p.read_text());summary=run['summary'];start=summary['startedAt']/1000;end=summary['finishedAt']/1000
 snapshots=[]
 for path in sorted(E.glob(f'snapshot-{mode}-*.json')):
  s=json.loads(path.read_text());ts=datetime.fromisoformat(s['at']).timestamp()
  if start-30<=ts<=end+120:
   snapshots.append({'atKst':datetime.fromtimestamp(ts,KST).isoformat(),'desired':s['group']['DesiredCapacity'],
                    'instances':len(s['group']['Instances']),'healthy':sum(x['TargetHealth']['State']=='healthy' for x in s['targets']),
                    'alarmStates':[{ 'name':a['AlarmName'],'state':a['StateValue']} for a in s['alarms']]})
 snapshots.sort(key=lambda item:item['atKst'])
 metrics=json.loads((E/f'cloudwatch-{mode}.json').read_text())
 points={}
 for m in metrics['MetricDataResults']:
  rows=[{'atKst':datetime.fromisoformat(t).astimezone(KST).isoformat(),'value':v} for t,v in zip(m['Timestamps'],m['Values']) if start-60<=datetime.fromisoformat(t).timestamp()<=end+60]
  points[m['Id']]=rows
 r={'startedAtKst':datetime.fromtimestamp(start,KST).isoformat(),'finishedAtKst':datetime.fromtimestamp(end,KST).isoformat(),
    'totals':summary['totals'],'p99Ms':summary['percentiles']['p99'],'outages':summary['outages'],
    'expandedToThreeHealthy':any(s['healthy']==3 for s in snapshots),'snapshots':snapshots,'metrics':points,
    'generator':run['generator'],'fullDurationSeconds':end-start}
 activities=json.loads((E/f'snapshot-{mode}-end.json').read_text())['activities']
 r['alarmDrivenActivities']=[a for a in activities if 'alarm' in a.get('Cause','').lower() and start-30<=datetime.fromisoformat(a['StartTime']).timestamp()<=end+120]
 result[mode]=r
(E/'scaling-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
lines=['# 실제 CPU·메모리 오토스케일링 결과','','요청은 합성 회원의 POST /movie-records,30RPS×600초다. CPU와 메모리 실험을 분리했으며 정책 알람이 실제 확장을 유발했는지 활동 로그를 확인했다.','',
 '| 실험 | 목표 | 정상3대 확인 | 전송/성공/실패 | 미전송 | p99 | 알람 기반 활동 |','|---|---|---|---|---|---|---|']
markup='<!doctype html><html lang="ko"><meta charset="utf-8"><title>실제 확장 검증</title><style>body{font:18px -apple-system,sans-serif;background:#f4f7fb;color:#12223b;margin:35px}section{display:none;background:white;padding:28px;border-radius:16px;margin:20px 0}section:target{display:block} table{border-collapse:collapse;width:100%;font-size:16px}td,th{padding:12px;border-bottom:1px solid #dde4ef;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}p{line-height:1.7}</style><h1>CPU·메모리 · 실제 확장과 요청 결과</h1><p>실제 AWS API·부하 원시 JSON의 증빙 뷰어입니다. AWS 콘솔 원본 화면과 구분합니다.</p>'
for mode,r in result.items():
 t=r['totals'];target='CPU60%' if mode=='cpu' else '메모리70%'
 cells=[mode,target,str(r['expandedToThreeHealthy']),f"{t['sent']}/{t['success']}/{t['failure']}",str(t['dropped']),str(r['p99Ms'])+'ms',str(len(r['alarmDrivenActivities']))]
 lines.append('| '+' | '.join(cells)+' |')
 metric=r['metrics'].get(mode,[])
 peak=max([x['value'] for x in metric],default=None)
 markup+=f'<section id="{mode}"><h2>{mode.upper()} · {target}</h2><p>실제 AWS API·HTTP 원시 JSON 뷰어 · AWS 콘솔 원본 화면 아님</p><p>{r["startedAtKst"]} → {r["finishedAtKst"]}</p><p>전송 {t["sent"]:,} / 성공 {t["success"]:,} / 실패 {t["failure"]:,} / 미전송 {t["dropped"]:,}<br>p99 {r["p99Ms"]}ms · 정상3대 확인 {r["expandedToThreeHealthy"]} · 알람 기반 활동 {len(r["alarmDrivenActivities"])} · 지표 최대 {peak:.2f}%</p><table><tr><th>시각(KST)</th><th>Desired</th><th>Instances</th><th>Healthy</th></tr>'
 shown=[]
 for item in r['snapshots']:
  if not shown or any(item[k]!=shown[-1][k] for k in ['desired','instances','healthy']):shown.append(item)
 if r['snapshots'] and shown[-1]!=r['snapshots'][-1]:shown.append(r['snapshots'][-1])
 for s in shown:
  markup+='<tr>'+''.join('<td>'+html.escape(str(s[k]))+'</td>' for k in ['atKst','desired','instances','healthy'])+'</tr>'
 markup+='</table><h3>실제 알람 기반 확장 활동</h3><pre>'+html.escape(json.dumps([{k:a.get(k) for k in ['StatusCode','Description','Cause','StartTime','EndTime']} for a in r['alarmDrivenActivities']],ensure_ascii=False,indent=2))+'</pre></section>'
lines += ['','## 해석','- 정상3대는 실제 타깃 healthy3을 확인한 경우만 표시한다. 원하는 용량3 설정만으로 성공이라고 하지 않는다.',
 '- 실패율은 failure/sent. 미전송은 별도로 표시한다. 장애 감지기는 연속3실패를 기준으로 하며, 순단0만으로 개별 실패0이라고 단정하지 않는다.',
 '- 실험 구간의 한시적인 정상 동작을 모든 장애·모든 운영 부하에 대한 무중단 보장으로 일반화하지 않는다.',
 '- CPU 실험 후 정책을 제거하고 정상2대로 복원한 뒤 메모리 실험을 수행한다. 두 신호의 원인을 섞지 않는다.',
 '- 새 타깃이 정상3대가 되면 제한된 부하 주입을 종료하고 나머지 요청 흐름을 계속 관측한다. 워밍업120초는 무한 안전 유예가 아니다.']
(HERE/'SCALING_RESULTS.md').write_text('\n'.join(lines)+'\n')
(E/'scaling-report.html').write_text(markup+'</html>')
print({k:{'healthy3':v['expandedToThreeHealthy'],'failure':v['totals']['failure'],'activities':len(v['alarmDrivenActivities'])} for k,v in result.items()})
