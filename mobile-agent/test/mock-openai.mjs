// Servidor OpenAI simulado: primero pide la calculadora, luego responde con el resultado.
import http from "node:http";
let n = 0;
export function startMock(port) {
  const srv = http.createServer((req, res) => {
    let body = "";
    req.on("data", (d) => (body += d));
    req.on("end", () => {
      const b = JSON.parse(body || "{}");
      const id = `chatcmpl-${++n}`;
      const last = b.messages?.at(-1);
      const msg = last?.role === "tool"
        ? { role: "assistant", content: `El resultado es ${last.content}.` }
        : { role: "assistant", content: "", tool_calls: [{ id: "call_1", type: "function", function: { name: "calculadora", arguments: JSON.stringify({ expresion: "2*(3+4)**2" }) } }] };
      if (b.stream) {
        res.writeHead(200, { "content-type": "text/event-stream" });
        const delta = msg.tool_calls
          ? { role: "assistant", tool_calls: [{ index: 0, id: "call_1", type: "function", function: msg.tool_calls[0].function }] }
          : { role: "assistant", content: msg.content };
        res.write(`data: ${JSON.stringify({ id, object: "chat.completion.chunk", created: 0, model: "mock", choices: [{ index: 0, delta, finish_reason: null }] })}\n\n`);
        res.write(`data: ${JSON.stringify({ id, object: "chat.completion.chunk", created: 0, model: "mock", choices: [{ index: 0, delta: {}, finish_reason: msg.tool_calls ? "tool_calls" : "stop" }] })}\n\n`);
        res.end("data: [DONE]\n\n");
      } else {
        res.writeHead(200, { "content-type": "application/json" });
        res.end(JSON.stringify({ id, object: "chat.completion", created: 0, model: "mock", choices: [{ index: 0, message: msg, finish_reason: msg.tool_calls ? "tool_calls" : "stop" }] }));
      }
    });
  });
  return new Promise((r) => srv.listen(port, "127.0.0.1", () => r(srv)));
}
