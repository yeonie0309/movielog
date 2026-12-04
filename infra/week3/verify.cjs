// Synthetic lab-only MySQL contract and actual ORM query count. Never log SQL/credentials.
const requireApp=require('node:module').createRequire('/app/package.json');
requireApp('reflect-metadata');
const assert=require('node:assert/strict');
const {DataSource}=requireApp('typeorm');
const {Member}=require('/app/dist/entity/member.entity');
const {Rating}=require('/app/dist/entity/rating.entity');
const {Favorite}=require('/app/dist/entity/favorite.entity');
const {MovieRecordService}=require('/app/dist/service/movie-record.service');
const {JwtService}=requireApp('@nestjs/jwt');
(async()=>{
 const queries=[];
 const logger={logQuery:q=>queries.push(q),logQueryError(){},logQuerySlow(){},logSchemaBuild(){},logMigration(){},log(){}};
 const db=new DataSource({type:'mysql',host:process.env.DB_HOST,port:3306,username:process.env.DB_USER,password:process.env.DB_PASSWORD,database:process.env.DB_NAME,entities:[Member,Rating,Favorite],synchronize:false,logger,logging:['query']});
 await db.initialize();
 const suffix=require('crypto').randomBytes(6).toString('hex');
 const member=await db.getRepository(Member).save({email:suffix+'@example.com',nickname:suffix,password:'synthetic-not-login'});
 const id=member.memberId;const service=new MovieRecordService(db);const jwt=new JwtService({secret:process.env.JWT_SECRET});
 const token=jwt.sign({sub:String(id),email:member.email},{expiresIn:600});
 async function post(body,t=token){const r=await fetch('http://127.0.0.1:3000/movie-records',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+t},body:JSON.stringify(body)});const value=await r.json();return {status:r.status,code:value.code};}
 const payload={movieId:900000000001,score:5,comment:'contract',addToFavorites:true};
 queries.length=0;await service.create(Number(id),payload);
 const statements=queries.map(q=>q.trim().split(/\s+/)[0].toUpperCase());
 const counts={};for(const q of statements)counts[q]=(counts[q]||0)+1;
 const operationCount={total:queries.length,statements:counts,memberReads:queries.filter(q=>/SELECT.*FROM `member`/is.test(q)).length,existenceReads:queries.filter(q=>/SELECT.*(?:COUNT|EXISTS)/is.test(q)).length};
 assert.equal(counts.INSERT,2);
 const duplicate=await post(payload);assert.equal(duplicate.status,409);assert.equal(duplicate.code,'RATING409_1');
 await db.getRepository(Favorite).save({member:{memberId:id},movieId:900000000002});
 const secondWrite=await post({...payload,movieId:900000000002});assert.equal(secondWrite.status,409);assert.equal(secondWrite.code,'FAVORITE409_1');
 const [rows]=await db.query('SELECT COUNT(*) AS n FROM rating WHERE member_id=? AND movie_id=?',[id,900000000002]);assert.equal(Number(rows.n),0);
 const missing=await post({...payload,movieId:900000000003},jwt.sign({sub:'999999999',email:'absent@example.com'},{expiresIn:600}));assert.equal(missing.status,404);assert.equal(missing.code,'MEMBER404_1');
 const [max]=await db.query("SHOW VARIABLES LIKE 'max_connections'");const [used]=await db.query("SHOW GLOBAL STATUS LIKE 'Max_used_connections'");
 await db.query('DELETE FROM favorite WHERE member_id=?',[id]);await db.query('DELETE FROM rating WHERE member_id=?',[id]);await db.query('DELETE FROM member WHERE member_id=?',[id]);
 console.log(JSON.stringify({at:new Date().toISOString(),version:process.env.APP_VERSION,operationCount,duplicate,secondWrite,rolledBackRatingCount:Number(rows.n),missing,maxConnections:Number(max.Value),maxUsedConnections:Number(used.Value),syntheticTestRowsRemoved:true},null,2));
 await db.destroy();
})().catch(e=>{console.error('Verification failed:',e.code||e.name);process.exitCode=1;});
