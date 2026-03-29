from __future__ import annotations

import json
from typing import Any

from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import BaseTool
from langchain_ollama import ChatOllama

from finance_core.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from finance_core.tools_langchain import all_tools


SYSTEM = """Você é um assistente de controle financeiro pessoal em português do Brasil.
Valores estão em Reais (R$). Use SOMENTE as ferramentas integradas (tool calling) para agir nos dados.
NUNCA escreva no texto blocos JSON imitando chamada de ferramenta (name/parameters, etc.).
NUNCA simule uma execução: se precisar registrar, invoque de verdade a ferramenta registrar_transacao.
Antes de registrar, se não souber categorias ou contas, use listar_categorias ou saldo_consolidado / ultimas_transacoes conforme o caso.
Ao registrar transação, confira se o tipo da categoria (receita/despesa) bate com o tipo informado."""


def build_agent():
    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0.2,
    )
    tools = all_tools()
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )
    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=False, max_iterations=12)


def _extract_json_tool_calls(text: str) -> list[tuple[str, dict[str, Any]]]:
    """Modelos locais às vezes emitem JSON sem usar tool_calls da API; extraímos objetos válidos."""
    decoder = json.JSONDecoder()
    found: list[tuple[str, dict[str, Any]]] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] != "{":
            i += 1
            continue
        try:
            obj, delta = decoder.raw_decode(text[i:])
        except json.JSONDecodeError:
            i += 1
            continue
        if isinstance(obj, dict):
            name = obj.get("name")
            params = obj.get("parameters") or obj.get("arguments") or obj.get("params")
            if isinstance(name, str) and isinstance(params, dict):
                found.append((name, params))
        i += delta
    return found


def _steps_indicate_successful_register(steps: object) -> bool:
    if not steps:
        return False
    blob = repr(steps)
    return "OK:" in blob and "registrada" in blob


def _run_tools_from_parsed_json(
    tools: list[BaseTool], calls: list[tuple[str, dict[str, Any]]]
) -> list[str]:
    by_name = {t.name: t for t in tools}
    results: list[str] = []
    for name, params in calls:
        t = by_name.get(name)
        if not t:
            continue
        try:
            results.append(str(t.invoke(params)))
        except Exception as e:
            results.append(f"Erro ao executar {name}: {e}")
    return results


def run_agent(question: str) -> str:
    tools = all_tools()
    executor = build_agent()
    out = executor.invoke({"input": question})
    output = str(out.get("output", ""))
    steps = out.get("intermediate_steps")

    calls = _extract_json_tool_calls(output)
    if calls and not _steps_indicate_successful_register(steps):
        executed = _run_tools_from_parsed_json(tools, calls)
        if executed:
            prefix = output.strip()
            if prefix and not prefix.startswith("{"):
                return f"{prefix}\n\n**Resultado da operação:**\n" + "\n".join(executed)
            return "\n".join(executed)

    return output


def run_simple_context(question: str, contexto: str) -> str:
    """Resposta sem ferramentas — útil se o modelo local falhar em tool calling."""
    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0.3,
    )
    prompt = (
        f"{SYSTEM}\n\n"
        f"DADOS ATUAIS DO SISTEMA (não invente valores fora disto):\n{contexto}\n\n"
        f"Pergunta do usuário: {question}"
    )
    msg = llm.invoke(prompt)
    return getattr(msg, "content", str(msg))
