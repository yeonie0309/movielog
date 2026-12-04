import { ConfigService } from "@nestjs/config";

function positive(config: ConfigService, key: string, fallback: number, maximum: number) {
  const value = Number(config.get(key, fallback));
  if (!Number.isInteger(value) || value < 1 || value > maximum) {
    throw new Error(`Invalid ${key}`);
  }
  return value;
}

export function databasePoolOptions(config: ConfigService) {
  return {
    // Keep the previous mysql2 default unless the deployment explicitly changes it.
    connectionLimit: positive(config, "DB_POOL_LIMIT", 10, 100),
    connectTimeout: positive(config, "DB_CONNECT_TIMEOUT_MS", 5000, 60000),
    waitForConnections: true,
    queueLimit: 0,
  };
}
