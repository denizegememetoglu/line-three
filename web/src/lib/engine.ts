import { EngineClient } from "../engine/client";

let client: EngineClient | null = null;

/** Single shared worker for the whole app (also survives React StrictMode double mounts). */
export function getEngine(): EngineClient {
  client ??= new EngineClient();
  return client;
}
