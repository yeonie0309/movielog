"""Real HTTP verification. Output contains neither passwords nor bearer tokens."""
import json
from pathlib import Path
import secrets
import urllib.error
import urllib.request
import provision as p

EVIDENCE=p.ROOT.parent.parent/'evidence/week10-backend'
EVIDENCE.mkdir(parents=True,exist_ok=True)
RESULTS=[]
BASE='http://'+p.state['public_ip']+':3000'

def clean(value):
    if isinstance(value,dict):
        return {k:('[REDACTED]' if any(s in k.lower() for s in ['token','password','secret']) else clean(v)) for k,v in value.items()}
    if isinstance(value,list): return [clean(v) for v in value]
    return value

def call(label, method, path, expected, body=None, token=None, check=None):
    headers={'Content-Type':'application/json','Origin':'http://localhost:5173'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body is not None else None,method=method,headers=headers)
    try:
        response=urllib.request.urlopen(req,timeout=20)
    except urllib.error.HTTPError as e:response=e
    data=json.loads(response.read())
    assert response.status==expected,(label,response.status,clean(data))
    if check:assert check(data),(label,clean(data))
    RESULTS.append({'label':label,'method':method,'path':path,'status':response.status,'cors':response.headers.get('Access-Control-Allow-Origin'),'response':clean(data),'pass':True})
    (EVIDENCE/'http-verification.json').write_text(json.dumps({'apiBaseUrl':BASE,'checks':RESULTS},ensure_ascii=False,indent=2))
    return data

def main():
    suffix=secrets.token_hex(4)
    fixture={'email':'deploy-'+suffix+'@example.com','password':secrets.token_urlsafe(16)+'Aa1!','nickname':'배포'+suffix}
    local=p.PRIVATE/'fixture.json';local.touch(mode=0o600);local.write_text(json.dumps(fixture))
    member=call('회원가입','POST','/v8/members',201,fixture)['result']['memberId']
    fixture['memberId']=member;local.write_text(json.dumps(fixture))
    call('회원가입 중복','POST','/v8/members',409,{k:v for k,v in fixture.items() if k!='memberId'})
    call('로그인 전 보호 API','GET','/v8/members/me',401)
    token=call('로그인','POST','/v8/auth/login',200,{'email':fixture['email'],'password':fixture['password']})['result']['accessToken']
    fixture['token']=token;local.write_text(json.dumps(fixture))
    call('로그인 후 내 정보','GET','/v8/members/me',200,token=token)
    call('평점 초기 빈 목록','GET',f'/v8/members/{member}/ratings',200,check=lambda d:d==[])
    call('즐겨찾기 초기 빈 목록','GET','/v8/favorites',200,token=token,check=lambda d:d['result']==[])
    call('평점 등록','POST','/v8/ratings',201,{'movieId':550,'score':4,'comment':'EC2 + private RDS 검증'},token)
    call('평점 재조회','GET',f'/v8/members/{member}/ratings',200,check=lambda d:len(d)==1 and d[0]['movieId']==550)
    call('평점 중복','POST','/v8/ratings',409,{'movieId':550,'score':5},token)
    call('즐겨찾기 등록','POST','/v8/favorites',201,{'movieId':550},token)
    call('즐겨찾기 여부','GET','/v8/favorites/550',200,token=token,check=lambda d:d['result']['isFavorite'] is True)
    call('즐겨찾기 목록','GET','/v8/favorites',200,token=token,check=lambda d:len(d['result'])==1)
    call('즐겨찾기 중복','POST','/v8/favorites',409,{'movieId':550},token)
    call('영화 기록 트랜잭션 성공','POST','/v8/movie-records',201,{'movieId':1999999001,'score':5,'comment':'transaction success','addToFavorites':True},token)
    call('영화 기록 사전 중복 실패','POST','/v8/movie-records',409,{'movieId':1999999001,'score':5,'addToFavorites':True},token)
    call('실패 후 평점 수 유지','GET',f'/v8/members/{member}/ratings',200,check=lambda d:len(d)==2)
    call('실패 후 즐겨찾기 수 유지','GET','/v8/favorites',200,token=token,check=lambda d:len(d['result'])==2)
    print('Real deployed HTTP checks passed:',len(RESULTS))

if __name__=='__main__':main()
