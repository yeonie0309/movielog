import { ValidationPipe, type INestApplication } from "@nestjs/common";
import { HttpExceptionFilter } from "./filter/http-exception.filter";
import { corsOrigins } from "./config/environment";

export function configureApp(
  app: INestApplication,
  env: NodeJS.ProcessEnv = process.env,
) {
  if (env.API_PREFIX) app.setGlobalPrefix(env.API_PREFIX);
  app.useGlobalFilters(new HttpExceptionFilter());
  app.useGlobalPipes(
    new ValidationPipe({
      transform: true,
      whitelist: true,
      forbidNonWhitelisted: true,
    }),
  );
  if (env.CORS_DISABLED !== "true") {
    app.enableCors({
      origin: corsOrigins(env),
      methods: ["GET", "POST", "PATCH", "DELETE"],
      allowedHeaders: ["Content-Type", "Authorization"],
      credentials: false,
    });
  }
}
