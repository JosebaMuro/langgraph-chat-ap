import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { test } from "node:test";
import { evaluate } from "../src/tools.mjs";
import { startMock } from "./mock-openai.mjs";

test("calculadora segura", () => {
  assert.equal(evaluate("2*(3+4)**2"), 98);
  assert.equal(Math.round(evaluate("sqrt(2)*pi") * 1000), 4443);
  assert.throws(() => evaluate("process.exit()"));
});

test("servidor del agente: hilo, run con herramienta y respuesta", async (t) => {
  const mock = await startMock(19999);
  const entry = process.env.AGENT_ENTRY || new URL("../src/server.mjs", import.meta.url).pathname;
  const proc = spawn(process.execPath, [entry], {
    env: { ...process.env, LGCHAT_PORT: "12024", FREELLMAPI_URL: "http://127.0.0.1:19999", FREELLMAPI_KEY: "x" },
    stdio: ["ignore", "inherit", "inherit"],
  });
  t.after(() => { proc.kill(); mock.close(); });
  const B = "http://127.0.0.1:12024";
  for (let i = 0; i < 50; i++) { try { if ((await fetch(B + "/ok")).ok) break; } catch {} await new Promise((r) => setTimeout(r, 200)); }
  const th = await (await fetch(B + "/threads", { method: "POST", headers: { "content-type": "application/json" }, body: "{}" })).json();
  const r = await fetch(`${B}/threads/${th.thread_id}/runs/stream`, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ assistant_id: "agent", input: { messages: [{ type: "human", content: "calcula" }] }, stream_mode: ["values", "messages-tuple"] }),
  });
  const text = await r.text();
  assert.equal(r.status, 200, text.slice(0, 300));
  assert.match(text, /El resultado es 98/);
  const st = await (await fetch(`${B}/threads/${th.thread_id}/state`)).json();
  const msgs = st.values.messages;
  console.log(JSON.stringify(msgs.map((m) => [m.type, m.content])));
  assert.equal(msgs.at(-1).content, "El resultado es 98.");
  assert.ok(msgs.some((m) => m.type === "tool" && m.content === "98"));
  const found = await (await fetch(B + "/threads/search", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ metadata: { graph_id: "agent" }, limit: 10 }) })).json();
  assert.equal(found.length, 1);
});
