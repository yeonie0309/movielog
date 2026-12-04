const { test } = require('node:test');
const assert = require('node:assert/strict');
const request = require('supertest');
const { ConfigService } = require('@nestjs/config');
const { databasePoolOptions } = require('../dist/database-options');
const { HealthController } = require('../dist/controller/health.controller');
const { memoryApp } = require('./helpers/memory-app.cjs');

test('pool configuration is explicit and rejects invalid values without echoing secrets', () => {
  assert.equal(databasePoolOptions(new ConfigService({})).connectionLimit, 10);
  assert.equal(databasePoolOptions(new ConfigService({ DB_POOL_LIMIT: '20' })).connectionLimit, 20);
  for (const value of ['0', '-1', '1.5', 'invalid', '101']) {
    assert.throws(() => databasePoolOptions(new ConfigService({ DB_POOL_LIMIT: value })), /DB_POOL_LIMIT/);
  }
  assert.equal(databasePoolOptions(new ConfigService({})).waitForConnections, true);
  assert.equal(databasePoolOptions(new ConfigService({})).connectTimeout, 5000);
});

test('liveness responds without waiting for an unavailable database', () => {
  const health = new HealthController({ query: () => { throw Error('Must not use DB for liveness'); } });
  assert.equal(health.live().status, 'ok');
});

test('optimized movie record removes prereads while real FK/UNIQUE and rollback protect data', async () => {
  const ctx = await memoryApp();
  const sql = [];
  try {
    const member = await ctx.members.save(ctx.members.create({
      email: 'infra3@example.com', nickname: '인프라3', password: 'test-only-not-a-real-hash',
    }));
    const auth = 'Bearer ' + ctx.jwt.sign({sub: String(member.memberId), email: member.email});
    const call = (movieId, favorite = true) => request(ctx.app.getHttpServer()).post('/movie-records')
      .set('Authorization', auth).send({movieId, score: 5, comment: 'test', addToFavorites: favorite});
    ctx.db.logger.logQuery = (query) => sql.push(query);
    const success = await call(550).expect(201);
    assert.ok(success.body.result.rating.createdAt);
    assert.equal(success.body.result.favorite.movieId, 550);
    assert.equal(sql.filter(q => /^INSERT INTO/.test(q)).length, 2);
    assert.equal(sql.some(q => /FROM "member"|COUNT\(|EXISTS\(/i.test(q)), false);
    // save() can issue SELECTs to reload generated columns; do not call these "two total SQL statements".
    // SQLite driver errors differ from MySQL errno 1062; MySQL 409 mapping is
    // covered by favorite-api.test.cjs and the real RDS run, not faked here.
    assert.ok((await call(550)).status >= 400);
    await ctx.favorites.save(ctx.favorites.create({member, movieId: 238}));
    assert.ok((await call(238)).status >= 400);
    assert.equal(await ctx.ratings.count(), 1, 'Second write duplicate must roll back first insert');
    const missingAuth = 'Bearer ' + ctx.jwt.sign({sub:'99999', email:'missing@example.com'});
    // SQLite FK error differs from MySQL errno 1452; assert actual no-write, MySQL mapping has separate tests/live proof.
    const missing = await request(ctx.app.getHttpServer()).post('/movie-records').set('Authorization', missingAuth)
      .send({movieId: 99, score: 5, addToFavorites: true});
    assert.ok(missing.status >= 400);
    assert.equal(await ctx.ratings.count(), 1);
    await ctx.db.query("CREATE TRIGGER infra3_second_write_failure BEFORE INSERT ON favorite BEGIN SELECT RAISE(ABORT,'controlled second write'); END;");
    try {
      await call(999).expect(500);
      assert.equal(await ctx.ratings.count(), 1);
      assert.equal(await ctx.favorites.count(), 2);
    } finally { await ctx.db.query('DROP TRIGGER infra3_second_write_failure'); }
    await call(999, false).expect(201).expect(r => assert.equal(r.body.result.favorite, null));
  } finally { await ctx.app.close(); }
});
