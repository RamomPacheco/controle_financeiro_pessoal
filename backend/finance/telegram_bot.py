"""
Bot do Telegram (API oficial, via webhook) para manipular contas, transações
e assinaturas pelo chat. Usa só `urllib` da stdlib — sem dependência nova.

Autorização: app pessoal, usuário único — em vez de JWT, só responde a
mensagens vindas de settings.TELEGRAM_ALLOWED_CHAT_ID.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation
from typing import Any

from django.conf import settings

from . import services
from .models import Account, Category, Goal, Subscription, Transaction, TransactionKind

HELP_TEXT = (
    "Comandos disponíveis:\n"
    "/ajuda — esta mensagem\n"
    "/saldo — saldo consolidado de todas as contas\n"
    "/resumo — receitas, despesas e resultado do mês atual\n"
    "/contas — lista contas e saldo de cada uma\n"
    "/categorias — lista categorias cadastradas\n"
    "/transacoes — últimas transações\n"
    "/nova <receita|despesa> <valor> <conta_id> [categoria_id] [descrição] — cria uma transação\n"
    "/excluir <id_transacao> — apaga uma transação\n"
    "/assinaturas — lista assinaturas mensais\n"
    "/nova_assinatura <nome> <valor> <dia> [plano] — cria uma assinatura\n"
    "/excluir_assinatura <id_assinatura> — apaga uma assinatura\n"
    "/metas — lista suas metas/sonhos ativos\n"
    "/nova_meta <nome> <valor_alvo> [AAAA-MM-DD] — cria uma meta\n"
    "/excluir_meta <id_meta> — apaga uma meta"
)


def send_message(chat_id: int | str, text: str) -> None:
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10)
    except urllib.error.URLError:
        pass


def handle_update(update: dict[str, Any]) -> None:
    message = update.get("message") or update.get("edited_message")
    if not message:
        return
    chat_id = message.get("chat", {}).get("id")
    text = (message.get("text") or "").strip()
    if chat_id is None or not text:
        return

    allowed = str(settings.TELEGRAM_ALLOWED_CHAT_ID or "")
    if not allowed or str(chat_id) != allowed:
        return

    reply = _dispatch(text)
    send_message(chat_id, reply)


def _dispatch(text: str) -> str:
    parts = text.split()
    cmd = parts[0].lower()
    args = parts[1:]

    handlers = {
        "/start": lambda _a: HELP_TEXT,
        "/ajuda": lambda _a: HELP_TEXT,
        "/help": lambda _a: HELP_TEXT,
        "/saldo": _cmd_saldo,
        "/resumo": _cmd_resumo,
        "/contas": _cmd_contas,
        "/categorias": _cmd_categorias,
        "/transacoes": _cmd_transacoes,
        "/nova": _cmd_nova_transacao,
        "/excluir": _cmd_excluir_transacao,
        "/assinaturas": _cmd_assinaturas,
        "/nova_assinatura": _cmd_nova_assinatura,
        "/excluir_assinatura": _cmd_excluir_assinatura,
        "/metas": _cmd_metas,
        "/nova_meta": _cmd_nova_meta,
        "/excluir_meta": _cmd_excluir_meta,
    }
    handler = handlers.get(cmd)
    if handler is None:
        return f"Comando não reconhecido: {cmd}\n\n{HELP_TEXT}"
    try:
        return handler(args)
    except Exception as exc:  # fronteira de input externo — nunca deixa subir
        return f"Erro ao processar comando: {exc}"


def _cmd_saldo(_args: list[str]) -> str:
    total = services.total_balance_all_accounts()
    return f"Saldo consolidado: R$ {total:.2f}"


def _cmd_resumo(_args: list[str]) -> str:
    from datetime import date

    today = date.today()
    s = services.month_summary(today.year, today.month)
    return (
        f"Resumo de {s.year}-{s.month:02d}:\n"
        f"Receitas: R$ {s.income:.2f}\n"
        f"Despesas: R$ {s.expense:.2f}\n"
        f"Resultado: R$ {s.balance_flow:.2f}"
    )


def _cmd_contas(_args: list[str]) -> str:
    accounts = list(Account.objects.all())
    if not accounts:
        return "Nenhuma conta cadastrada."
    lines = [f"#{a.id} {a.name}: R$ {services.account_balance(a):.2f}" for a in accounts]
    return "\n".join(lines)


def _cmd_categorias(_args: list[str]) -> str:
    categories = list(Category.objects.all())
    if not categories:
        return "Nenhuma categoria cadastrada."
    return "\n".join(f"#{c.id} {c.name} ({c.kind})" for c in categories)


def _cmd_transacoes(_args: list[str]) -> str:
    txs = services.recent_transactions(10)
    if not txs:
        return "Nenhuma transação registrada."
    lines = []
    for t in txs:
        sign = "+" if t.kind == TransactionKind.INCOME else "-"
        desc = f" — {t.description}" if t.description else ""
        lines.append(f"#{t.id} {t.occurred_on} {sign}R$ {t.amount:.2f} ({t.account.name}){desc}")
    return "\n".join(lines)


def _cmd_nova_transacao(args: list[str]) -> str:
    if len(args) < 3:
        return "Uso: /nova <receita|despesa> <valor> <conta_id> [categoria_id] [descrição]"

    kind_arg = args[0].lower()
    kind_map = {"receita": TransactionKind.INCOME, "despesa": TransactionKind.EXPENSE}
    if kind_arg not in kind_map:
        return "Tipo inválido: use 'receita' ou 'despesa'."
    kind = kind_map[kind_arg]

    try:
        amount = Decimal(args[1])
    except InvalidOperation:
        return f"Valor inválido: {args[1]}"

    try:
        account = Account.objects.get(pk=int(args[2]))
    except (ValueError, Account.DoesNotExist):
        return f"Conta #{args[2]} não encontrada."

    category = None
    description_start = 3
    if len(args) > 3 and args[3].isdigit():
        try:
            category = Category.objects.get(pk=int(args[3]))
        except Category.DoesNotExist:
            return f"Categoria #{args[3]} não encontrada."
        description_start = 4
    description = " ".join(args[description_start:]) or None

    from datetime import date

    t = Transaction.objects.create(
        account=account,
        category=category,
        amount=amount,
        kind=kind,
        occurred_on=date.today(),
        description=description,
    )
    return f"Transação #{t.id} criada: {kind_arg} de R$ {amount:.2f} em {account.name}."


def _cmd_excluir_transacao(args: list[str]) -> str:
    if not args:
        return "Uso: /excluir <id_transacao>"
    try:
        t = Transaction.objects.get(pk=int(args[0]))
    except (ValueError, Transaction.DoesNotExist):
        return f"Transação #{args[0]} não encontrada."
    t.delete()
    return f"Transação #{args[0]} excluída."


def _cmd_assinaturas(_args: list[str]) -> str:
    subs = list(Subscription.objects.all())
    if not subs:
        return "Nenhuma assinatura cadastrada."
    lines = []
    for s in subs:
        status = "ativa" if s.is_active else "inativa"
        plan = f" ({s.plan})" if s.plan else ""
        lines.append(f"#{s.id} {s.name}{plan}: R$ {s.amount:.2f}/mês, dia {s.due_day} [{status}]")
    return "\n".join(lines)


def _cmd_nova_assinatura(args: list[str]) -> str:
    if len(args) < 3:
        return "Uso: /nova_assinatura <nome> <valor> <dia> [plano]"
    name = args[0]
    try:
        amount = Decimal(args[1])
    except InvalidOperation:
        return f"Valor inválido: {args[1]}"
    try:
        due_day = int(args[2])
    except ValueError:
        return f"Dia inválido: {args[2]}"
    if not 1 <= due_day <= 31:
        return "Dia de cobrança deve ser entre 1 e 31."
    plan = " ".join(args[3:])

    s = Subscription.objects.create(name=name, amount=amount, due_day=due_day, plan=plan)
    return f"Assinatura #{s.id} criada: {name} — R$ {amount:.2f}/mês, dia {due_day}."


def _cmd_excluir_assinatura(args: list[str]) -> str:
    if not args:
        return "Uso: /excluir_assinatura <id_assinatura>"
    try:
        s = Subscription.objects.get(pk=int(args[0]))
    except (ValueError, Subscription.DoesNotExist):
        return f"Assinatura #{args[0]} não encontrada."
    s.delete()
    return f"Assinatura #{args[0]} excluída."


def _cmd_metas(_args: list[str]) -> str:
    goals = list(Goal.objects.filter(is_active=True))
    if not goals:
        return "Nenhuma meta ativa cadastrada."
    lines = []
    for g in goals:
        prazo = f", prazo {g.target_date.isoformat()}" if g.target_date else ""
        lines.append(f"#{g.id} {g.name}: R$ {g.current_amount:.2f} / R$ {g.target_amount:.2f}{prazo}")
    return "\n".join(lines)


def _cmd_nova_meta(args: list[str]) -> str:
    if len(args) < 2:
        return "Uso: /nova_meta <nome> <valor_alvo> [AAAA-MM-DD]"
    name = args[0]
    try:
        target_amount = Decimal(args[1])
    except InvalidOperation:
        return f"Valor inválido: {args[1]}"

    target_date = None
    if len(args) > 2:
        from datetime import date as date_cls

        try:
            target_date = date_cls.fromisoformat(args[2])
        except ValueError:
            return f"Data inválida: {args[2]} (use AAAA-MM-DD)"

    g = Goal.objects.create(name=name, target_amount=target_amount, target_date=target_date)
    return f"Meta #{g.id} criada: {name} — R$ {target_amount:.2f}."


def _cmd_excluir_meta(args: list[str]) -> str:
    if not args:
        return "Uso: /excluir_meta <id_meta>"
    try:
        g = Goal.objects.get(pk=int(args[0]))
    except (ValueError, Goal.DoesNotExist):
        return f"Meta #{args[0]} não encontrada."
    g.delete()
    return f"Meta #{args[0]} excluída."
