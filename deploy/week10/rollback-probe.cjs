// Disposable, explicitly approved RDS lab only. Never install in a shared DB.
const fs = require('node:fs');
const mysql = require('/opt/movielog/node_modules/mysql2/promise');
const trigger = 'week10_fixture_favorite_failure';

async function main() {
  const c = JSON.parse(fs.readFileSync(process.env.BOOTSTRAP_ENV_FILE, 'utf8'));
  if (!/^movielog-pe10-challenge-/.test(c.labName) ||
      !Number.isSafeInteger(c.memberId) || c.memberId < 1 || c.movieId !== 1999999002) {
    throw new Error('Refusing non-lab probe configuration');
  }
  const operation = process.argv[2];
  if (!['install', 'remove', 'snapshot'].includes(operation)) throw Error('Unknown probe operation');
  const db = await mysql.createConnection({
    host: c.host, user: 'lab_admin', password: c.masterPassword, database: 'movie_db',
    ssl: { ca: fs.readFileSync('/etc/movielog/rds-ca.pem', 'utf8'), rejectUnauthorized: true, verifyIdentity: true },
  });
  try {
    const [members] = await db.execute('SELECT email FROM member WHERE member_id=?', [c.memberId]);
    if (members.length !== 1 || !/^deploy-[a-f0-9]+@example\.com$/.test(members[0].email)) {
      throw Error('Refusing non-fixture member');
    }
    if (operation === 'install') {
      // Failure occurs ONLY when the prior rating INSERT is visible inside this transaction.
      await db.query(`CREATE TRIGGER ${trigger} BEFORE INSERT ON favorite FOR EACH ROW
        BEGIN
          IF NEW.member_id = ${c.memberId} AND NEW.movie_id = ${c.movieId}
            AND EXISTS (SELECT 1 FROM rating WHERE member_id=NEW.member_id AND movie_id=NEW.movie_id)
          THEN SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO=1644,
            MESSAGE_TEXT='week10_rating_visible_then_second_write_failure';
          END IF;
        END`);
    } else if (operation === 'remove') {
      await db.query(`DROP TRIGGER IF EXISTS ${trigger}`);
    }
    const [rows] = await db.execute(`SELECT
      (SELECT COUNT(*) FROM rating WHERE member_id=? AND movie_id=?) AS ratingRows,
      (SELECT COUNT(*) FROM favorite WHERE member_id=? AND movie_id=?) AS favoriteRows`,
      [c.memberId, c.movieId, c.memberId, c.movieId]);
    const [triggers] = await db.execute(`SELECT ACTION_STATEMENT AS statement
      FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA='movie_db' AND TRIGGER_NAME=?`, [trigger]);
    console.log(JSON.stringify({ operation, fixtureMemberId: c.memberId, movieId: c.movieId,
      rows: rows[0], installedTriggerCount: triggers.length,
      triggerStatement: triggers[0]?.statement ?? null }, null, 2));
  } finally { await db.end(); }
}
main().catch((error) => {
  console.error('Scoped rollback probe failed:', error.code ?? 'PRECONDITION', error.errno ?? '');
  process.exitCode=1;
});
