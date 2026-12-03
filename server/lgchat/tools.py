"""Herramientas del agente. Todas son locales e inocuas (sin acceso a archivos ni shell)."""
from __future__ import annotations

import ast
import math
import operator
from datetime import datetime

from langchain_core.tools import tool

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_FUNCS = {name: getattr(math, name) for name in (
    "sqrt", "sin", "cos", "tan", "log", "log10", "exp", "floor", "ceil", "factorial")}
_FUNCS.update(abs=abs, round=round)
_CONSTS = {"pi": math.pi, "e": math.e}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("exponente demasiado grande")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ValueError("expresión no permitida")


@tool
def calculadora(expresion: str) -> str:
    """Calcula una expresión matemática, p. ej. '2*(3+4)**2' o 'sqrt(2)*pi'."""
    try:
        return str(_eval(ast.parse(expresion, mode="eval")))
    except Exception as exc:  # noqa: BLE001 - se devuelve el error al modelo
        return f"Error: {exc}"


@tool
def fecha_hora() -> str:
    """Devuelve la fecha y hora local actuales del equipo donde corre el servidor."""
    return datetime.now().astimezone().strftime("%A %d/%m/%Y %H:%M:%S %Z")


TOOLS = [calculadora, fecha_hora]
