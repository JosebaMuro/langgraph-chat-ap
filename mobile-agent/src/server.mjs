// Servidor del agente para Android: API de LangGraph (subconjunto que usa la
// interfaz) en 127.0.0.1:2024, sin Python ni tsx.
import { serve } from "@hono/node-server";
import { createEmbedServer } from "@langchain/langgraph-api/experimental/embed";
import { MemorySaver } from "@langchain/langgraph";
import { Hono } from "hono";
import { cors } from "hono/cors";
import { graph } from "./graph.mjs";
import { MemoryThreads } from "./threads.mjs";

const PORT = Number(process.env.LGCHAT_PORT || 2024);
const HOST = process.env.LGCHAT_HOST || "127.0.0.1";

const checkpointer = new MemorySaver();
const embed = createEmbedServer({
  graph: { agent: graph.compile({ checkpointer }) },
  threads: new MemoryThreads(),
  checkpointer,
});

const app = new Hono();
app.use("*", cors({ origin: "*", allowHeaders: ["*"], allowMethods: ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], exposeHeaders: ["*"] }));
app.get("/ok", (c) => c.json({ ok: true }));
app.get("/info", (c) => c.json({ version: "lgchat-mobile-1.1.0", flags: {} }));
app.route("/", embed);

serve({ fetch: app.fetch, port: PORT, hostname: HOST }, () =>
  console.log(`[lgchat] agente escuchando en http://${HOST}:${PORT}`));
