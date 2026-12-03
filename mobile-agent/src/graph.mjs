// Grafo del agente: modelo (vía FreeLLMAPI, API compatible con OpenAI) + herramientas.
import { AIMessage, SystemMessage } from "@langchain/core/messages";
import { END, MessagesAnnotation, START, StateGraph } from "@langchain/langgraph";
import { ToolNode, toolsCondition } from "@langchain/langgraph/prebuilt";
import { ChatOpenAI } from "@langchain/openai";
import { freeLlmApiBase, freeLlmApiKey, resetKey } from "./freellmapi.mjs";
import { TOOLS } from "./tools.mjs";

const MODEL = process.env.LGCHAT_MODEL || "auto";
const SYSTEM = process.env.LGCHAT_SYSTEM_PROMPT ||
  "Eres un asistente útil. Responde en el idioma del usuario. Usa las herramientas cuando te ayuden a dar una respuesta exacta.";

async function agente(state) {
  let apiKey;
  try {
    apiKey = await freeLlmApiKey();
  } catch (e) {
    return { messages: [new AIMessage(`El servicio FreeLLMAPI del teléfono no está listo: ${e.message}. Espera unos segundos y vuelve a intentarlo.`)] };
  }
  const model = new ChatOpenAI({
    model: MODEL, temperature: 0.3, apiKey, maxRetries: 1,
    configuration: { baseURL: freeLlmApiBase() },
  }).bindTools(TOOLS);
  try {
    const reply = await model.invoke([new SystemMessage(SYSTEM), ...state.messages]);
    return { messages: [reply] };
  } catch (e) {
    if (e?.status === 401) resetKey();
    return { messages: [new AIMessage(
      `No pude obtener respuesta de FreeLLMAPI (${e.message}).\n\n` +
      "Si es la primera vez, añade al menos una clave de proveedor (por ejemplo OpenRouter, Groq o Gemini) " +
      "en el panel de FreeLLMAPI: botón de la llave, arriba a la derecha de la app.")] };
  }
}

export const graph = new StateGraph(MessagesAnnotation)
  .addNode("agente", agente)
  .addNode("tools", new ToolNode(TOOLS))
  .addEdge(START, "agente")
  .addConditionalEdges("agente", toolsCondition, { tools: "tools", [END]: END })
  .addEdge("tools", "agente");
