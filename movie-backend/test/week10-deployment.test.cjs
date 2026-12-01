const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
require("reflect-metadata");
const { ConfigService } = require("@nestjs/config");
const { environmentFiles, validateEnvironment, corsOrigins, databaseOptions } = require("../dist/config/environment");
const request = require("supertest");
const { memoryApp } = require("./helpers/memory-app.cjs");

const production = () => ({
  NODE_ENV: "production", DB_HOST: "example.rds.amazonaws.com", DB_NAME: "movie_db",
  DB_USER: "movie_app", DB_PASSWORD: "test-only-not-a-real-password",
  JWT_SECRET: "test-only-deployment-signing-secret-at-least-32-bytes",
  DB_SSL: "true", DB_SSL_CA_FILE: "/test-only/ca.pem", FRONTEND_ORIGIN: "http://localhost:5173",
});

test("deployment: production never loads the legacy/local env file", () => {
  assert.deepEqual(environmentFiles("production"), [".env.production"]);
  assert.deepEqual(environmentFiles("local"), [".env.local", ".env"]);
});

test("deployment: missing production credentials fail without echoing their contents", () => {
  for (const key of ["DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD", "JWT_SECRET", "FRONTEND_ORIGIN"]) {
    const env = production(); delete env[key];
    assert.throws(() => validateEnvironment(env), /required/);
  }
  assert.throws(() => validateEnvironment({ ...production(), JWT_SECRET: "short" }), /32 bytes/);
  assert.throws(() => validateEnvironment({ ...production(), DB_HOST: "localhost" }), /deployment database/);
});

test("deployment: production cannot disable CORS, TLS or certificate validation", () => {
  assert.throws(() => validateEnvironment({ ...production(), CORS_DISABLED: "true" }), /CORS/);
  assert.throws(() => validateEnvironment({ ...production(), DB_SSL: "false" }), /TLS/);
  assert.throws(() => validateEnvironment({ ...production(), DB_SSL_CA_FILE: "" }), /TLS/);
  assert.throws(() => validateEnvironment({ ...production(), PORT: "NaN" }), /port/);
});

test("deployment: origins are exact, support both workbook and legacy variable names", () => {
  assert.deepEqual(corsOrigins({ FRONTEND_ORIGIN: "http://localhost:5173, https://app.example.com" }),
    ["http://localhost:5173", "https://app.example.com"]);
  assert.deepEqual(corsOrigins({ CORS_ORIGINS: "http://localhost:5173" }), ["http://localhost:5173"]);
  for (const origin of ["*", "https://example.com/path", "null", "https://user:pass@example.com"]) {
    assert.throws(() => validateEnvironment({ ...production(), FRONTEND_ORIGIN: origin }), /exact/);
  }
});

test("deployment: all runtime DB modes keep synchronize false; production verifies CA", () => {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "movielog-week10-config-"));
  try {
    const cert = path.join(folder, "public-test-ca.pem");
    fs.writeFileSync(cert, "public-test-CA-content");
    const env = validateEnvironment({ ...production(), DB_SSL_CA_FILE: cert });
    const options = databaseOptions(new ConfigService(env));
    assert.equal(options.synchronize, false);
    assert.equal(options.database, "movie_db");
    assert.equal(options.ssl.rejectUnauthorized, true);
    assert.equal(options.ssl.verifyIdentity, true);
    assert.equal(options.ssl.ca, "public-test-CA-content");
    assert.equal(databaseOptions(new ConfigService(validateEnvironment({}))).synchronize, false);
  } finally {
    fs.rmSync(folder, { recursive: true });
  }
});

test("deployment: real Nest prefix, browser preflight, auth and Swagger agree", async () => {
  const ctx = await memoryApp({ API_PREFIX: "v8", FRONTEND_ORIGIN: "http://localhost:5173" });
  const server = ctx.app.getHttpServer();
  try {
    const preflight = await request(server).options("/v8/members")
      .set("Origin", "http://localhost:5173")
      .set("Access-Control-Request-Method", "POST")
      .set("Access-Control-Request-Headers", "content-type").expect(204);
    assert.equal(preflight.headers["access-control-allow-origin"], "http://localhost:5173");
    const blocked = await request(server).options("/v8/members")
      .set("Origin", "https://untrusted.example.com")
      .set("Access-Control-Request-Method", "POST");
    assert.equal(blocked.headers["access-control-allow-origin"], undefined);
    await request(server).get("/v8/members/me").expect(401);
    await request(server).post("/v8/members").send({
      email: "deployment@example.com", nickname: "배포테스트", password: "TestOnly24!Password",
    }).expect(201);
    const login = await request(server).post("/v8/auth/login").send({
      email: "deployment@example.com", password: "TestOnly24!Password",
    }).expect(200);
    await request(server).get("/v8/members/me")
      .set("Authorization", "Bearer " + login.body.result.accessToken).expect(200);
    const doc = await request(server).get("/swagger-ui-json").expect(200);
    assert.ok(doc.body.paths["/v8/favorites"].post.responses[409]);
    assert.deepEqual(doc.body.paths["/v8/favorites"].post.security, [{ bearer: [] }]);
    assert.ok(Object.keys(doc.body.paths).every((path) => path.startsWith("/v8/")));
  } finally {
    await ctx.app.close();
  }
});
