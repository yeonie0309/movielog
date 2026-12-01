// One-time explicit schema initialization, never runtime synchronize.
// Execute as root on EC2 with BOOTSTRAP_ENV_FILE pointing to a 0600 JSON file.
const fs = require('node:fs');
const mysql = require('/opt/movielog/node_modules/mysql2/promise');
async function main() {
  const config = JSON.parse(fs.readFileSync(process.env.BOOTSTRAP_ENV_FILE, 'utf8'));
  const connection = await mysql.createConnection({
    host: config.host, port: 3306, user: 'lab_admin', password: config.masterPassword,
    ssl: { ca: fs.readFileSync('/etc/movielog/rds-ca.pem', 'utf8'), rejectUnauthorized: true, verifyIdentity: true },
    multipleStatements: false,
  });
  try {
    const statements = fs.readFileSync('/tmp/week10/schema.sql', 'utf8')
      .replace(/^--.*$/gm, '').split(';').map(s => s.trim()).filter(Boolean);
    for (const statement of statements) await connection.query(statement);
    await connection.query("CREATE USER IF NOT EXISTS 'movie_app'@'%' IDENTIFIED BY ?", [config.appPassword]);
    await connection.query("GRANT SELECT, INSERT, UPDATE, DELETE ON movie_db.* TO 'movie_app'@'%'");
    const [tables] = await connection.query('SHOW TABLES FROM movie_db');
    console.log('Explicit movie_db schema initialized; tables:', tables.length, '; application user has CRUD only.');
  } finally { await connection.end(); }
}
main().catch(() => { console.error('Database bootstrap failed; inspect protected server logs.'); process.exitCode = 1; });
