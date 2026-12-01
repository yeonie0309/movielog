const fs = require('node:fs');
const mysql = require('/opt/movielog/node_modules/mysql2/promise');
async function main() {
  const env = Object.fromEntries(fs.readFileSync('/etc/movielog/production.env','utf8').trim().split('\n').map(line => {
    const index=line.indexOf('=');return [line.slice(0,index),line.slice(index+1)];
  }));
  const db=await mysql.createConnection({host:env.DB_HOST,user:env.DB_USER,password:env.DB_PASSWORD,database:env.DB_NAME,
    ssl:{ca:fs.readFileSync(env.DB_SSL_CA_FILE,'utf8'),rejectUnauthorized:true,verifyIdentity:true}});
  try {
    const [tls]=await db.query("SHOW SESSION STATUS LIKE 'Ssl_cipher'");
    const [tables]=await db.query('SHOW TABLES');
    const [grants]=await db.query('SHOW GRANTS FOR CURRENT_USER()');
    console.log(JSON.stringify({database:env.DB_NAME,tls:tls[0].Value,tables,grants},null,2));
  } finally {await db.end();}
}
main().catch(()=>{console.error('DB inspection failed');process.exitCode=1;});
