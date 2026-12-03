"""Grafo LangGraph del agente: modelo de chat + herramientas (patrón ReAct)."""
from __future__ import annotations

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from lgchat import config
from lgchat.tools import TOOLS

CFG = config.load()


def _build_model():
    provider = CFG["provider"].lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=CFG["model"], temperature=CFG["temperature"],
                          base_url=CFG["base_url"] or "http://127.0.0.1:11434")
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model=CFG["model"], temperature=CFG["temperature"],
                          base_url=CFG["base_url"] or None, api_key=CFG["api_key"] or "sin-clave")
    return None  # demo


MODEL = _build_model()


def agente(state: MessagesState):
    if MODEL is None:
        return {"messages": [AIMessage(content=(
            "Modo demostración: no hay ningún modelo configurado.\n\n"
            f"Edita `{config.config_path()}` y pon `provider` en `ollama` u `openai` "
            "(ver el manual de usuario). Después reinicia la aplicación."))]}
    msgs = [SystemMessage(content=CFG["system_prompt"]), *state["messages"]]
    try:
        reply = MODEL.bind_tools(TOOLS).invoke(msgs)
    except Exception as exc:  # noqa: BLE001 - mostrar el fallo en el chat en vez de romper
        reply = AIMessage(content=(
            f"No pude contactar con el modelo ({CFG['provider']} / {CFG['model']}): {exc}\n\n"
            "Comprueba que el servidor del modelo está arrancado y la configuración en "
            f"`{config.config_path()}`."))
    return {"messages": [reply]}


builder = StateGraph(MessagesState)
builder.add_node("agente", agente)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_edge(START, "agente")
builder.add_conditional_edges("agente", tools_condition, {"tools": "tools", END: END})
builder.add_edge("tools", "agente")
graph = builder.compile()
