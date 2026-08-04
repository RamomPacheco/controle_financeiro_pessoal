# Delegação automática — agentes cavecrew

Este projeto define três subagentes em `.claude/agents/`. Regras de delegação:

- **Busca de código / localização de símbolos** ("onde X é definido", "quem chama Y",
  "lista usos de Z", "mapeia esse diretório"): sempre delegue ao **cavecrew-investigator**
  em vez de buscar diretamente na thread principal. Ele é read-only e retorna tabela
  `path:line` comprimida.

- **Revisão de diff, branch, PR ou arquivo** ("revisa esse diff", "audita esse arquivo"):
  sempre delegue ao **cavecrew-reviewer**. Ele retorna um achado por linha com severidade
  (🔴 bug / 🟡 risco / 🔵 nit / ❓ pergunta).

- **cavecrew-builder** (edição cirúrgica de 1–2 arquivos): NÃO delegar automaticamente.
  Usar apenas quando o usuário pedir explicitamente — edições costumam depender do
  contexto da conversa principal.

Exceção geral: se a tarefa depende de contexto já presente na conversa que o subagente
não teria, resolva na thread principal e explique por quê.
