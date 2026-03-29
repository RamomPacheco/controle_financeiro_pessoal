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
Valores estão em Reais (R$).

Regras de ferramentas:
- Chame só o necessário: perguntas simples costumam precisar de 1–2 ferramentas, não mais.
- Depois de receber o resultado de uma ferramenta, use-o para responder ao usuário em português. NÃO fique chamando ferramentas em loop.
- Se já tiver dados para responder, termine com uma mensagem final em texto (sem nova chamada de ferramenta).
- NUNCA escreva JSON de nome/parameters no texto; use apenas tool calling real.
- Para registrar, invoque registrar_transacao. Se faltar categoria, listar_categorias; se o usuário pedir categoria nova, criar_categoria antes de registrar.
- Parcelamento: num_parcelas > 1 e valor = TOTAL (ex. 20000 em 20x). descricao é opcional. Não use \"Receita\"/\"Despesa\" como nome de categoria — use nomes como Transporte, Moradia.
- Ao registrar, o tipo da categoria (receita/despesa) deve coincidir com o tipo da transação."""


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
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        max_iterations=32,
        max_execution_time=180.0,
        early_stopping_method="force",
        handle_parsing_errors=True,
        return_intermediate_steps=True,
        stream_runnable=False,
    )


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


_STOPPED_PHRASES = (
    "agent stopped due to",
    "iteration limit",
    "time limit",
    "max iterations",
)


def _looks_like_iteration_cap_answer(text: str) -> bool:
    t = text.lower()
    return any(p in t for p in _STOPPED_PHRASES)


def _summarize_after_iteration_cap(question: str, obs_blob: str) -> str:
    """Resposta final quando o executor parou por limite — o modo 'generate' não existe no RunnableAgent."""
    if not obs_blob.strip():
        return (
            "O assistente atingiu o limite de passos sem concluir. "
            "Peça algo mais objetivo, use o modo **Somente contexto**, ou divida em duas mensagens "
            "(por exemplo: primeiro \"liste categorias\", depois registre a transação)."
        )
    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0.2,
    )
    tail = obs_blob[-14000:] if len(obs_blob) > 14000 else obs_blob
    prompt = (
        "O fluxo do agente atingiu o limite de iterações. Com base APENAS nas observações abaixo "
        "(saídas reais das ferramentas), responda em português de forma direta ao usuário. "
        "Não invente valores que não apareçam no texto.\n\n"
        f"Observações:\n{tail}\n\nPergunta do usuário:\n{question}"
    )
    msg = llm.invoke(prompt)
    return getattr(msg, "content", str(msg))


def _tool_observation_lines(steps: object) -> list[str]:
    lines: list[str] = []
    for step in steps or []:
        if isinstance(step, (list, tuple)) and len(step) >= 2:
            obs = step[-1]
            if isinstance(obs, str) and obs.strip():
                lines.append(obs.strip())
    return lines


def _merge_tool_feedback_into_output(output: str, steps: object) -> str:
    """O modelo às vezes ignora o texto retornado pelas ferramentas; garantimos que o utilizador veja o resultado real."""
    obs_lines = _tool_observation_lines(steps)
    if not obs_lines:
        return output
    joined = "\n".join(obs_lines).lower()
    out_low = output.lower()
    if "ok:" in joined and ("registrada" in joined or "parcelada" in joined):
        if "ok:" not in out_low or ("registrada" not in out_low and "parcelada" not in out_low):
            return output.rstrip() + "\n\n**Confirmado no sistema:**\n" + "\n".join(obs_lines[-6:])
    if "não encontrad" in joined and "não encontrad" not in out_low:
        return output.rstrip() + "\n\n**Retorno das ferramentas:**\n" + "\n".join(obs_lines[-8:])
    return output


def _observations_blob(steps: object) -> str:
    if not steps:
        return ""
    parts: list[str] = []
    for step in steps:
        if isinstance(step, (list, tuple)) and len(step) >= 2:
            obs = step[-1]
            if isinstance(obs, str):
                parts.append(obs)
    return "\n".join(parts)


def _steps_indicate_successful_register(steps: object) -> bool:
    if not steps:
        return False
    blob = repr(steps)
    return ("OK:" in blob and "registrada" in blob) or ("OK:" in blob and "parcelada" in blob)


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
    obs = _observations_blob(steps)

    scan = f"{output}\n{obs}"
    calls = _extract_json_tool_calls(scan)
    if calls and not _steps_indicate_successful_register(steps):
        executed = _run_tools_from_parsed_json(tools, calls)
        if executed:
            prefix = output.strip()
            if prefix and not _looks_like_iteration_cap_answer(prefix) and not prefix.startswith("{"):
                return f"{prefix}\n\n**Resultado da operação:**\n" + "\n".join(executed)
            return "\n".join(executed)

    if _looks_like_iteration_cap_answer(output):
        return _summarize_after_iteration_cap(question, obs)

    return _merge_tool_feedback_into_output(output, steps)


SIMPLE_CONTEXT_EXTRA = """
IMPORTANTE: Neste modo você NÃO tem ferramentas e NÃO pode cadastrar, editar ou apagar dados no sistema.
Se o usuário pedir para registrar lançamento, criar transação ou alterar valores, responda claramente que isso só é possível
no modo "Agente (ferramentas)" do aplicativo. Não finja que executou o pedido."""


def run_simple_context(question: str, contexto: str) -> str:
    """Resposta sem ferramentas — útil se o modelo local falhar em tool calling."""
    llm = ChatOllama(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0.3,
    )
    prompt = (
        f"{SYSTEM}\n{SIMPLE_CONTEXT_EXTRA}\n\n"
        f"DADOS ATUAIS DO SISTEMA (não invente valores fora disto):\n{contexto}\n\n"
        f"Pergunta do usuário: {question}"
    )
    msg = llm.invoke(prompt)
    return getattr(msg, "content", str(msg))
