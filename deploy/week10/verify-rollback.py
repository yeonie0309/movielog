"""Approved temporary favorite failure; actual API + MySQL read-back proof."""
import datetime
import json
import subprocess
import provision as p
import verify as v

def main():
    if not p.RUN.startswith('challenge-'):
        raise RuntimeError('Refusing original lab; use an isolated challenge run')
    fixture=json.loads((p.PRIVATE/'fixture.json').read_text())
    member=fixture['memberId']; movie=1999999002
    config=p.PRIVATE/'probe.json'; config.touch(mode=0o600)
    config.write_text(json.dumps({'labName':p.NAME,'host':p.state['db_host'],
      'masterPassword':p.state['master_password'],'memberId':member,'movieId':movie}))
    args=['-i',str(p.PRIVATE/'ssh.pem'),'-o','StrictHostKeyChecking=yes',
      '-o','UserKnownHostsFile='+str(p.PRIVATE/'known_hosts')]
    host='ec2-user@'+p.state['public_ip']
    def run(cmd):
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
        if r.returncode:
            (p.PRIVATE/'probe-error.txt').write_text(r.stderr)
            raise RuntimeError('Scoped probe SSH failed; secret output suppressed')
        return r.stdout
    def probe(operation):
        output=run(['ssh',*args,host,
          'sudo env BOOTSTRAP_ENV_FILE=/tmp/week10/probe.json /opt/node/bin/node '
          '/tmp/week10/rollback-probe.cjs '+operation])
        return json.loads(output)
    steps={}; installed=False
    v.RESULTS[:]=json.loads((p.EVIDENCE/'http-verification.json').read_text())['checks']
    start=len(v.RESULTS)
    payload={'movieId':movie,'score':4,'comment':'real RDS rollback verification','addToFavorites':True}
    try:
        run(['scp',*args,str(config),str(p.ROOT/'rollback-probe.cjs'),host+':/tmp/week10/'])
        run(['ssh',*args,host,'sudo chmod 600 /tmp/week10/probe.json'])
        steps['before']=probe('snapshot')
        assert steps['before']['rows']=={'ratingRows':0,'favoriteRows':0}
        installed=True
        steps['fault']=probe('install')
        assert steps['fault']['installedTriggerCount']==1
        v.call('실제 두 번째 저장 강제 실패','POST','/v8/movie-records',500,payload,fixture['token'],
          check=lambda d:d['code']=='COMMON500')
        steps['afterFailure']=probe('snapshot')
        assert steps['afterFailure']['rows']=={'ratingRows':0,'favoriteRows':0}
        v.call('롤백 후 공개 평점 조회','GET',f'/v8/members/{member}/ratings',200,
          check=lambda d:len(d)==2 and all(x['movieId']!=movie for x in d))
        v.call('롤백 후 즐겨찾기 여부','GET',f'/v8/favorites/{movie}',200,token=fixture['token'],
          check=lambda d:d['result']['isFavorite'] is False)
        steps['faultRemoved']=probe('remove'); installed=False
        assert steps['faultRemoved']['installedTriggerCount']==0
        v.call('장애 제거 후 같은 요청 재시도','POST','/v8/movie-records',201,payload,fixture['token'])
        steps['afterRetry']=probe('snapshot')
        assert steps['afterRetry']['rows']=={'ratingRows':1,'favoriteRows':1}
        v.call('재시도 후 평점 조회','GET',f'/v8/members/{member}/ratings',200,
          check=lambda d:len([x for x in d if x['movieId']==movie])==1)
        v.call('재시도 후 즐겨찾기 조회','GET',f'/v8/favorites/{movie}',200,token=fixture['token'],
          check=lambda d:d['result']['isFavorite'] is True)
        v.call('성공 후 중복 요청','POST','/v8/movie-records',409,payload,fixture['token'])
        steps['afterDuplicate']=probe('snapshot')
        assert steps['afterDuplicate']['rows']=={'ratingRows':1,'favoriteRows':1}
        steps['verifiedAtUtc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        steps['httpChecks']=v.RESULTS[start:]
        steps['pass']=True
        (p.EVIDENCE/'rollback-verification.json').write_text(json.dumps(steps,ensure_ascii=False,indent=2))
        print('Actual RDS rollback, retry and duplicate checks passed:',len(v.RESULTS)-start)
    finally:
        try:
            if installed:probe('remove')
        finally:
            run(['ssh',*args,host,'sudo rm -f /tmp/week10/probe.json'])
            config.unlink(missing_ok=True)

if __name__=='__main__':main()
