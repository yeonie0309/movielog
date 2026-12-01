# 10주차 NestJS 배포

기존 9주차 API를 유지하면서 실행 환경과 배포 경계를 분리한다. 새 업무 API는 추가하지 않는다.

## 실행 환경

| 구분 | 설정 | 데이터베이스 | 스키마 |
|---|---|---|---|
| 로컬 | `.env.local` → 기존 `.env` 호환 | 기존 `umc_movie`, 3307 | 자동 변경 안 함 |
| 테스트 | 테스트별 명시적 설정 | sql.js 인메모리 | 테스트에서만 생성 |
| 운영 | `NODE_ENV=production`, `.env.production` 또는 프로세스 환경 변수 | 비공개 RDS `movie_db`, 3306 | `schema.sql` 명시 적용, `synchronize:false` |

실제 환경 파일은 Git에서 제외한다. 예제 파일에는 비밀값을 채우지 않는다. 운영 DB 연결은 RDS CA 인증서와 호스트 이름을 검증한다. 앱 계정에는 SELECT/INSERT/UPDATE/DELETE만 부여하고 DDL 권한은 부여하지 않는다.

## 배포 순서

1. `movie-backend/.env.local.example`을 참고해 로컬 설정을 준비한다. 기존 DB를 지우지 않는다.
2. 로컬 Node 24.15.0에서 `bash deploy/week10/package.sh`를 실행한다. 테스트·타입 검사 후 `dist`, package manifest, lockfile만 압축한다.
3. AWS 계정·리전·요금·사용 기간과 삭제 계획을 확인하고 리소스 생성 승인을 받는다. `provision.py create-approved`는 이 실습 전용 리소스만 생성한다. 계정 고정값은 본인 계정에 맞게 검토해야 한다.
4. SSH는 실습자 IP/32, API 3000도 실습자 IP/32, RDS 3306은 앱 EC2 보안 그룹에서만 허용한다. RDS 외부 공개는 끈다.
5. `/tmp/week10`으로 압축 파일과 설치 스크립트·서비스 파일·스키마·초기화 스크립트를 전송하고 `sudo bash /tmp/week10/install-server.sh`를 실행한다.
6. RDS가 available이 되면 `python3 deploy/week10/start.py`로 스키마를 명시적으로 생성하고 systemd 서비스를 시작한다. 초기화용 관리자 비밀 파일은 서버에서 즉시 제거한다. 운영 환경 파일은 root 소유 0600으로 유지한다.
7. SSH 세션을 닫은 뒤 `python3 deploy/week10/verify.py`로 실제 HTTP 검증을 실행한다. 응답 기록에서는 토큰·비밀번호를 가린다.
8. 허용된 프론트 Origin에서 실제 브라우저 응답 읽기까지 확인한다. curl OPTIONS 성공만으로 브라우저 연동 성공으로 간주하지 않는다.
9. 증빙 확보 후 사용자와 합의한 시점에 `python3 deploy/week10/cleanup.py delete-approved`를 실행한다. 삭제 중에는 기다렸다가 다시 실행하여 네트워크 리소스까지 제거한다.

## Flutter 연결

```sh
flutter run -d chrome --web-port 5173 --dart-define=MOVIELOG_API_BASE_URL=http://EC2_PUBLIC_IP:3000
```

서버 `API_PREFIX=v8`, `FRONTEND_ORIGIN=http://localhost:5173`과 맞춘다. 앱의 기존 회원가입·로그인·평점·즐겨찾기 Service는 `/v8` 경로를 사용한다. 배포 서버 Origin별로 토큰 저장 키를 분리하므로 공용 워크북의 기존 JWT를 자체 서버에 전달하지 않는다. TMDB Client에는 MovieLog JWT를 붙이지 않는다.

이 HTTP 실습 구성은 HTTPS 서비스 완성을 뜻하지 않는다. HTTPS 페이지에서 HTTP API를 호출하면 혼합 콘텐츠로 차단된다. 제출 확인 후 서버를 삭제하면 위 API 주소는 더 이상 응답하지 않는다.

## 재현과 보안

- `.local/`에는 계정별 임시 상태·비밀번호·SSH 키가 있으므로 제출·업로드·캡처하지 않는다.
- `schema.sql`은 이번 실습 DB 전용이며 기존 로컬 도서/영화 DB에는 실행하지 않는다.
- 새 실습 DB에서만 테스트 계정과 테스트 영화 번호를 사용한다.
- 중복 사전 검사 실패는 첫 INSERT 이전 실패이므로 그것만으로 실제 두 번째 쓰기의 롤백을 입증했다고 표현하지 않는다.
- 로컬 Node와 EC2 Node의 major를 맞추고 EC2에서는 잠금 파일로 운영 의존성을 다시 설치한다. 로컬 node_modules를 복사하지 않는다.

참고: [NestJS 환경 설정](https://docs.nestjs.com/techniques/configuration), [EC2와 RDS 연결](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ConnectToInstance.EC2.html), [RDS MySQL TLS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html), [RDS 요금](https://aws.amazon.com/rds/mysql/pricing/), [IPv4 요금](https://aws.amazon.com/vpc/pricing/).

## 선택 미션의 실제 RDS 롤백 검증 재현

별도의 리소스 생성·관리자 비밀값 전송·일시적인 DB 트리거 변경·리소스 삭제 승인을 받은 폐기용 실습에서만 수행한다. 원래 실습의 삭제된 상태 파일을 재사용하지 않는다.

`MOVIELOG_LAB_RUN=challenge-20261202`를 동일하게 지정하면 새 리소스 이름과 `.local/challenge-20261202`의 비공개 상태, 별도 증빙 폴더를 사용한다. 기본 실습의 기존 사진·응답 파일은 덮어쓰지 않는다.

1. 승인된 새 EC2/RDS에 동일 빌드를 배포하고 `start.py`로 초기화한다.
2. `verify.py`로 기본 API 흐름을 검증하고 전용 테스트 회원을 생성한다.
3. `verify-rollback.py`는 테스트 회원과 영화 `1999999002`에만 적용되는 임시 BEFORE INSERT 트리거를 설치한다. 같은 트랜잭션에서 앞선 평점 INSERT가 보일 때만 즐겨찾기 저장을 실패시킨다.
4. 실제 HTTP 500 이후 DB에서 해당 평점·즐겨찾기 모두 0건인지 확인하고 API로도 재조회한다.
5. 트리거를 제거하고 같은 요청을 재시도한다. 201 응답과 각 1건 저장을 확인하고, 중복 요청 409 이후 각 1건 유지를 확인한다.
6. 관리자 비밀 파일과 트리거는 finally에서 제거한다. 실행 결과는 `rollback-verification.json`에 저장하며 비밀번호·JWT·DB endpoint는 포함하지 않는다.
7. 증빙을 확보하면 `cleanup.py delete-approved`, 삭제 완료 후 `audit-cleanup.py`로 전용 리소스 잔여 0건을 확인하고 로컬 임시 자격 증명을 제거한다.

트리거는 테스트 도구이며 애플리케이션 배포 스키마나 서비스 코드에는 포함하지 않는다. 공유 DB나 기존 사용자의 데이터에 적용하지 않는다.
