import type { Server } from "node:http";

/** Keep target sockets alive beyond the lab ALB's 60-second idle timeout. */
export function configureHttpServer(server: Server): void {
  server.keepAliveTimeout = 65_000;
  server.headersTimeout = 66_000;
}
