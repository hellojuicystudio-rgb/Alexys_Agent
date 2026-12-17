# Alexys Agent

Orquestrador pessoal. Este repositório é público: não guarda dados pessoais, chaves de API nem tokens.

## Como funciona

- O celular decide se o pedido é local (alarme, lembrete, mensagem agendada) ou se é delegado.
- Pedidos pesados vão para o orquestrador, que divide o trabalho entre as equipes.
- Os resultados voltam para o celular.
- A memória fica em outro repositório, privado.

## Estrutura

- `orquestrador/`: papel (`AGENTS.md`) e personalidade (`soul.md`) do gerente.
- `agentes/`: equipes (designer, codagem, revisão, auditor), cada uma com os mesmos dois arquivos.
- `catalogo/`: lista de modelos e provedores gratuitos. `atualizar.py` gera `modelos.json` a partir da API pública do OpenRouter, sem IA.
- `src/`: roteador (decide local ou delegar), fila (pedidos pendentes) e memória.
- `.github/workflows/`: `run-task.yml` (disparado pelo app) e `routines.yml` (rotina diária do catálogo).
- `seguranca/`: política de aprovação. Ações de risco pedem confirmação, e dados financeiros não são usados.
- `skills/`: skills do projeto.

## Rodar localmente

```bash
python3 catalogo/atualizar.py
python3 -c "from src.roteador.roteador import decidir; print(decidir('me cria um alarme'))"
```

## Segredos

Chaves e tokens ficam só nos Secrets do GitHub (*Settings → Secrets and variables → Actions*). Nunca em arquivos do repositório.
