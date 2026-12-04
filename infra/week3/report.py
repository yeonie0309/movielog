#!/usr/bin/env python3
"""Derive every displayed measurement from actual redacted result files."""
from datetime import datetime,timezone,timedelta
import html
import json
from pathlib import Path
import statistics

HERE=Path(__file__).resolve().parent
E=HERE/'evidence'
KST=timezone(timedelta(hours=9))

def build():
 rows=[]
 for phase in ['baseline','pool','optimized']:
  samples=[r for p in E.glob(f'samples-{phase}-*.json') for r in json.loads(p.read_text()) if 'cpuPercent' in r]
  for p in sorted(E.glob(f'vpc-{phase}-*.json'),key=lambda p:int(p.stem.rsplit('-',1)[1])):
   value=json.loads(p.read_text());s=value['summary'];t=s['totals'];rps=value['scenario']['load']['rps']
   window=[x for x in samples if s['startedAt']<=x['at']<=s['startedAt']+40000]
   row={'phase':phase,'targetRps':rps,'startKst':datetime.fromtimestamp(s['startedAt']/1000,KST).isoformat(),
        'throughputRps':t['success']/((s['finishedAt']-s['startedAt'])/1000),'sentRps':t['sent']/40,
        'p95Ms':s['percentiles']['p95'],'p99Ms':s['percentiles']['p99'],'totals':t,
        'errorPercent':100*t['failure']/max(1,t['sent']),'droppedPercent':100*t['dropped']/max(1,t['sent']+t['dropped']),
        'generator':value['generator'],'sampleCount':len(window)}
   if window:
    row.update({'appCpuMean':statistics.mean(x['cpuPercent'] for x in window),'appCpuMax':max(x['cpuPercent'] for x in window),
                'threadsConnectedMax':max(x['Threads_connected'] for x in window),'threadsRunningMax':max(x['Threads_running'] for x in window),
                'maxUsedConnections':max(x.get('Max_used_connections',0) for x in window),
                'eventLoopP99MaxSeconds':max(x.get('nodejs_eventloop_lag_p99_seconds',0) for x in window)})
   rows.append(row)
 inflections={}
 for phase in ['baseline','pool','optimized']:
  group=[r for r in rows if r['phase']==phase]
  if not group:continue
  candidates=[r for r in group if (r['p99Ms'] or 0)>=1000 or r['throughputRps']<r['targetRps']*.9]
  inflections[phase]={'observed':bool(candidates),'row':candidates[0] if candidates else group[-1],
                     'absoluteServerCapacityProven':False,'reason':'관측 경계: p99≥1초 또는 성공 처리량<목표90%. 미전송·발생기 CPU의 영향을 분리해 해석한다.'}
 result={'conditions':{'apps':2,'instanceType':'t4g.micro','loadGeneratorCount':1,'cpuMode':'unlimited','stageSeconds':40,'timeoutMs':5000,
                      'pool':{'baseline':10,'pool':20,'optimized':20},'databaseMaxConnections':60},'rows':rows,'inflections':inflections}
 (E/'measurement-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 lines=['# 개선 전후 실제 부하 측정','',
  '모든 수치는 evidence/vpc-{단계}-{RPS}.json과 같은 단계의 samples 파일에서 계산했다. 측정 도구 영향이 포함되므로 관측 꺾임을 서버 단독의 절대 최대 처리량으로 주장하지 않는다.','',
  '| 단계 | 목표 RPS | 성공 처리량 | p99(ms) | HTTP/전송 실패율 | 미전송 | 발생기 CPU(1코어100%) | DB 연결/실행 최대 |',
  '|---|---:|---:|---:|---:|---:|---:|---|']
 table=[]
 for r in rows:
  cells=[r['phase'],str(r['targetRps']),f"{r['throughputRps']:.2f}",str(r['p99Ms']),f"{r['errorPercent']:.5f}% ({r['totals']['failure']}건)",str(r['totals']['dropped']),
         f"{r['generator']['processCpuPercent']:.1f}%",f"{r.get('threadsConnectedMax','미수집')}/{r.get('threadsRunningMax','미수집')}"]
  lines.append('| '+' | '.join(cells)+' |');table.append(cells)
 lines += ['','## 해석의 범위','- 세 단계는 같은 앱 2대·부하 서버 1대·RDS·CPU Unlimited 조건이다. 단계마다 새 합성 회원/JWT와 고유 counter를 사용했다.',
  '- 단일 회차 순차 실험이며 배포 후 JIT/캐시·시간·누적 합성 데이터 크기는 완전히 통제하지 않았다. 작은 수치 차이를 통계적 개선으로 단정하지 않는다.',
  '- 성공 처리량은 성공 건수/드레인 포함 실제 실행시간, 실패율은 failure/sent다. dropped는 보내지 못한 요청이며 HTTP 실패에 포함하지 않는다.',
  '- 관측 꺾임은 p99≥1초 또는 성공 처리량<목표90%인 첫 측정 지점으로 표를 해석한 값이다. 드문 ALB502는 실패율에 그대로 포함하되, 단독 오류1건을 용량 꺾임으로 정의하지 않는다.',
  '- 높은 부하 비교 후 ALB502 지표를 발견해, 후속 확장 실험의 최종 이미지에서는 서버 keep-alive65초/headers66초를 적용했다. 앞선 성능 표를 이 수정 후 결과로 바꿔 표시하지 않는다.',
  '- p99는 완료 응답의 지연 분포다. timeout/network는 지연 표본에서 빠질 수 있으므로 실패 수를 반드시 함께 본다.',
  '- 발생기 CPU100%는 한 코어다. 단일 Node 발생기의 높은 CPU/미전송이 있으면 더 강한 발생기·복수 워커로 한계를 재검증해야 한다.',
  '- 원문 예시의600RPS·pool-first 병목을 본인 결과로 옮기지 않는다. 풀 확대가 악화하면 그 사실도 기록한다.',
  '- 실제 SQL: 기존 START+SELECT5+INSERT2+COMMIT=9 → 개선 START+SELECT2+INSERT2+COMMIT=6. 논리적 두 저장과 전체 왕복 수를 구분한다.',
  '- 과거 Infra2 Standard 실험의 목표800RPS, p99=1956ms, 실패0/미전송4676은 역사적 기록이다. 재개 실험은 Unlimited라 과거 대비 변화 전체를 코드 효과로 돌리지 않는다.','',
  '## 추가 처리량 개선 아이디어','- 발생기 미전송이 크면 먼저 발생기의 멀티워커/코어 예산을 분리한다. 평균 quantile을 내지 말고 개별 지연 표본을 합쳐 p99를 산출한다.',
  '- 실제 프로파일링으로 이벤트 루프·직렬화·ORM 생성 컬럼 reload 비용을 확인한 뒤, 응답 계약을 유지하는 명시적 INSERT/RETURNING 대안 등을 검토한다. MySQL 지원 여부를 확인하고 무조건 적용하지 않는다.',
  '- pool은 앱 대수×풀+수집/관리 여유≤DB max_connections를 만족시킨다. 확장 단계는15×3+관측3=48≤60으로 변경한다.',
  '- 대기열 상한·요청 deadline·부하 차단을 함께 설계한다. connectTimeout은 풀 대기 제한이 아니다. FK/UNIQUE/트랜잭션은 유지한다.']
 (HERE/'RESULTS.md').write_text('\n'.join(lines)+'\n')
 headings=['단계','목표 RPS','201 처리량','p99 ms','실패율(건수)','미전송','발생기 CPU','DB 연결/실행']
 markup='<!doctype html><html lang="ko"><meta charset="utf-8"><title>Infra3 실제 측정 증빙</title><style>body{font:17px -apple-system,sans-serif;background:#f4f7fb;color:#12223b;margin:35px}section{display:none;background:white;padding:24px;border-radius:14px;margin:18px 0}section:target{display:block} table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #d9e2ef;padding:12px;text-align:left}th{background:#eaf0fb}p{line-height:1.65}small{color:#465a76}</style><h1>Infra 3주차 · 실제 실행 결과</h1><p>실행 원시 JSON을 계산한 증빙 뷰어입니다. AWS 콘솔·터미널 원본 화면이 아닙니다.</p>'
 for phase in ['baseline','pool','optimized']:
  selected=[row for row in table if row[0]==phase]
  markup+='<section id="'+phase+'"><h2>'+phase+'</h2><p>실제 실행 JSON 계산 뷰어 · AWS 콘솔/터미널 원본 화면 아님</p><table><tr>'+''.join('<th>'+x+'</th>' for x in headings)+'</tr>'+''.join('<tr>'+''.join('<td>'+html.escape(x)+'</td>' for x in row)+'</tr>' for row in selected)+'</table><p>동일 앱2대 / 부하1대 / CPU Unlimited / 40초 / timeout5초. 미전송은 HTTP 실패와 구분합니다.</p></section>'
 markup+='<section id="sql"><h2>실제 MySQL SQL 수와 무결성 검증</h2>'
 for phase in ['baseline','optimized']:
  p=E/f'mysql-contract-{phase}.json'
  if p.exists():markup+='<h3>'+phase+'</h3><pre>'+html.escape(p.read_text())+'</pre>'
 markup+='</section><small>근거: vpc-*.json / samples-*.json / mysql-contract-*.json / measurement-summary.json</small></html>'
 (E/'measurement-report.html').write_text(markup)
 print(json.dumps({'rows':len(rows),'phases':list(inflections)},ensure_ascii=False))

if __name__=='__main__':build()
