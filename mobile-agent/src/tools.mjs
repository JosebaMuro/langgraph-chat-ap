// Herramientas del agente (mismas que la versión de escritorio en Python).
import { tool } from "@langchain/core/tools";
import { z } from "zod";

const FUNCS = {
  sqrt: Math.sqrt, sin: Math.sin, cos: Math.cos, tan: Math.tan, log: Math.log,
  log10: Math.log10, exp: Math.exp, floor: Math.floor, ceil: Math.ceil, abs: Math.abs,
  round: Math.round,
  factorial: (n) => { if (n < 0 || n > 170 || !Number.isInteger(n)) throw new Error("factorial no válido"); let r = 1; for (let i = 2; i <= n; i++) r *= i; return r; },
};
const CONSTS = { pi: Math.PI, e: Math.E };

/** Evaluador de expresiones seguro (sin eval): + - * / // % ** paréntesis, funciones y constantes. */
export function evaluate(src) {
  const toks = src.match(/\d+(?:\.\d+)?(?:e[+-]?\d+)?|\*\*|\/\/|[A-Za-z_]\w*|[-+*/%(),]/gi);
  if (!toks || toks.join("") !== src.replace(/\s+/g, "")) throw new Error("expresión no permitida");
  let i = 0;
  const peek = () => toks[i];
  const next = () => toks[i++];
  const expect = (t) => { if (next() !== t) throw new Error(`se esperaba ${t}`); };
  function expr() { let v = term(); while (peek() === "+" || peek() === "-") v = next() === "+" ? v + term() : v - term(); return v; }
  function term() {
    let v = unary();
    while (["*", "/", "//", "%"].includes(peek())) {
      const op = next(); const r = unary();
      v = op === "*" ? v * r : op === "/" ? v / r : op === "//" ? Math.floor(v / r) : v % r;
    }
    return v;
  }
  function unary() { if (peek() === "-") { next(); return -unary(); } if (peek() === "+") { next(); return unary(); } return power(); }
  function power() { const b = atom(); if (peek() === "**") { next(); const e = unary(); if (Math.abs(e) > 1000) throw new Error("exponente demasiado grande"); return b ** e; } return b; }
  function atom() {
    const t = next();
    if (t === undefined) throw new Error("expresión incompleta");
    if (t === "(") { const v = expr(); expect(")"); return v; }
    if (/^\d/.test(t)) return Number(t);
    if (t in CONSTS) return CONSTS[t];
    if (t in FUNCS) {
      expect("("); const args = [expr()];
      while (peek() === ",") { next(); args.push(expr()); }
      expect(")"); return FUNCS[t](...args);
    }
    throw new Error(`símbolo no permitido: ${t}`);
  }
  const v = expr();
  if (i !== toks.length) throw new Error("expresión no permitida");
  return v;
}

export const calculadora = tool(
  async ({ expresion }) => { try { return String(evaluate(expresion)); } catch (e) { return `Error: ${e.message}`; } },
  { name: "calculadora", description: "Calcula una expresión matemática, p. ej. '2*(3+4)**2' o 'sqrt(2)*pi'.",
    schema: z.object({ expresion: z.string() }) },
);

export const fecha_hora = tool(
  async () => new Date().toLocaleString("es-ES", { dateStyle: "full", timeStyle: "long" }),
  { name: "fecha_hora", description: "Devuelve la fecha y hora local actuales del teléfono.", schema: z.object({}) },
);

export const TOOLS = [calculadora, fecha_hora];
