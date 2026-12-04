const {test}=require('node:test');
const assert=require('node:assert/strict');
const http=require('node:http');
const {setTimeout:delay}=require('node:timers/promises');
const {configureHttpServer}=require('../dist/http-server-options');

test('target connection remains reusable beyond Node default idle close window',async()=>{
 const server=http.createServer((req,res)=>res.end('ok'));
 configureHttpServer(server);
 assert.ok(server.keepAliveTimeout>60_000,'Target must outlive the ALB idle timeout');
 assert.ok(server.headersTimeout>server.keepAliveTimeout);
 let connections=0;server.on('connection',()=>connections++);
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const agent=new http.Agent({keepAlive:true,maxSockets:1});
 const call=()=>new Promise((resolve,reject)=>{
  const req=http.get({host:'127.0.0.1',port:server.address().port,path:'/',agent},res=>{res.resume();res.on('end',resolve)});
  req.on('error',reject);
 });
 try {
  await call();await delay(6200);await call();
  assert.equal(connections,1,'Connection should survive a >6s idle gap');
 }finally{agent.destroy();server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
});
