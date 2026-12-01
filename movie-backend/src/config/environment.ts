import { ConfigService } from "@nestjs/config";
import type { TypeOrmModuleOptions } from "@nestjs/typeorm";
import { readFileSync } from "node:fs";
import { Member } from "../entity/member.entity";
import { Rating } from "../entity/rating.entity";
import { Favorite } from "../entity/favorite.entity";

export function environmentFiles(mode = process.env.NODE_ENV) {
  return mode === "production" ? [".env.production"] : [".env.local", ".env"];
}

export function corsOrigins(env: NodeJS.ProcessEnv) {
  const raw = env.FRONTEND_ORIGIN ?? env.CORS_ORIGINS ?? "http://localhost:5173";
  return [...new Set(raw.split(",").map((value) => value.trim()).filter(Boolean))];
}

export function validateEnvironment(env: Record<string, unknown>) {
  const mode = String(env.NODE_ENV ?? "local");
  if (!["local", "development", "test", "production"].includes(mode)) {
    throw new Error("NODE_ENV must be local, development, test or production.");
  }
  const production = mode === "production";
  const required = production
    ? ["DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD", "JWT_SECRET"]
    : [];
  for (const key of required) {
    if (typeof env[key] !== "string" || !String(env[key]).trim()) {
      throw new Error(`${key} is required in production.`);
    }
  }
  if (production && ["localhost", "127.0.0.1", "::1"].includes(String(env.DB_HOST))) {
    throw new Error("Production DB_HOST must point to the deployment database.");
  }
  if (production && (!env.JWT_SECRET || Buffer.byteLength(String(env.JWT_SECRET)) < 32)) {
    throw new Error("JWT_SECRET must contain at least 32 bytes.");
  }
  if (production && env.CORS_DISABLED === "true") {
    throw new Error("CORS cannot be disabled in production.");
  }
  if (production && !String(env.FRONTEND_ORIGIN ?? env.CORS_ORIGINS ?? "").trim()) {
    throw new Error("FRONTEND_ORIGIN is required in production.");
  }
  const origins = corsOrigins(env as NodeJS.ProcessEnv);
  for (const origin of origins) {
    try {
      const parsed = new URL(origin);
      if (!["http:", "https:"].includes(parsed.protocol) || parsed.origin !== origin) throw new Error();
    } catch {
      throw new Error("CORS origins must be exact HTTP(S) origins without paths or wildcards.");
    }
  }
  const apiPrefix = String(env.API_PREFIX ?? "");
  if (apiPrefix !== "" && apiPrefix !== "v8") {
    throw new Error("API_PREFIX must be empty or v8 for the MovieLog client.");
  }
  const port = Number(env.PORT ?? 3000);
  const dbPort = Number(env.DB_PORT ?? (production ? 3306 : 3307));
  for (const value of [port, dbPort]) {
    if (!Number.isInteger(value) || value < 1 || value > 65535) throw new Error("Invalid server or DB port.");
  }
  const ssl = String(env.DB_SSL ?? (production ? "true" : "false"));
  if (!["true", "false"].includes(ssl)) throw new Error("DB_SSL must be true or false.");
  if (production && (ssl !== "true" || !String(env.DB_SSL_CA_FILE ?? "").trim())) {
    throw new Error("Production RDS requires TLS and DB_SSL_CA_FILE.");
  }
  return { ...env, NODE_ENV: mode, PORT: port, DB_PORT: dbPort, DB_SSL: ssl };
}

export function databaseOptions(config: ConfigService): TypeOrmModuleOptions {
  let ssl: { ca: string; rejectUnauthorized: true; verifyIdentity: true } | undefined;
  if (config.get("DB_SSL", "false") === "true") {
    try {
      ssl = { ca: readFileSync(config.getOrThrow<string>("DB_SSL_CA_FILE"), "utf8"), rejectUnauthorized: true, verifyIdentity: true };
    } catch {
      throw new Error("Cannot read the configured RDS CA certificate.");
    }
  }
  return {
    type: "mysql",
    host: config.get("DB_HOST", "127.0.0.1"),
    port: Number(config.get("DB_PORT", 3307)),
    username: config.get("DB_USER", "umc_week2"),
    password: config.get("DB_PASSWORD", ""),
    database: config.get("DB_NAME", "umc_movie"),
    entities: [Member, Rating, Favorite],
    synchronize: false,
    logging: false,
    charset: "utf8mb4",
    timezone: "Z",
    ssl,
    extra: { connectionLimit: 5, connectTimeout: 10000 },
    retryAttempts: 3,
    retryDelay: 1000,
  };
}
