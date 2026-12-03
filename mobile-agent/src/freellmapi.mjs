// Obtiene la clave unificada del FreeLLMAPI integrado (modo escritorio,
// FREEAPI_DESKTOP=1: solo se concede a peticiones desde el propio teléfono).
const BASE = process.env.FREELLMAPI_URL || "http://127.0.0.1:3001";
let cached = null;

export function freeLlmApiBase() { return `${BASE}/v1`; }

export async function freeLlmApiKey() {
  if (process.env.FREELLMAPI_KEY) return process.env.FREELLMAPI_KEY;
  if (cached) return cached;
  const s = await fetch(`${BASE}/api/auth/desktop-session`, { method: "POST" });
  if (!s.ok) throw new Error(`FreeLLMAPI no responde (sesión HTTP ${s.status})`);
  const { token } = await s.json();
  const k = await fetch(`${BASE}/api/settings/api-key`, { headers: { Authorization: `Bearer ${token}` } });
  if (!k.ok) throw new Error(`FreeLLMAPI no da la clave (HTTP ${k.status})`);
  cached = (await k.json()).apiKey;
  return cached;
}

export function resetKey() { cached = null; }
