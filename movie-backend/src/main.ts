import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module";
import { configureSwagger } from "./swagger";
import { configureApp } from "./configure-app";
import { configureHttpServer } from "./http-server-options";

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  configureApp(app);
  configureSwagger(app);
  app.enableShutdownHooks();
  configureHttpServer(app.getHttpServer());
  await app.listen(Number(process.env.PORT ?? 3000), "0.0.0.0");
}
void bootstrap();
