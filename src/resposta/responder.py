"""Gera a resposta do agente para um pedido e grava em resposta.txt.

Pedidos locais (alarme, lembrete, mensagem agendada) são tratados no celular.
Os demais vão para um modelo gratuito do OpenRouter, usando a chave guardada
em Secrets (OPENROUTER_API_KEY). Nunca falha: qualquer erro vira texto na resposta.
"""
import json
import os
import urllib.request
from pathlib import Path

from src.roteador.roteador import decidir

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = Path("resposta.txt")
CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"


def _instrucoes() -> str:
    partes = []
    for caminho in ("orquestrador/soul.md", "orquestrador/AGENTS.md"):
        arq = RAIZ / caminho
        if arq.exists():
            partes.append(arq.read_text(encoding="utf-8"))
    partes.append("Responda em português, de forma direta e curta.")
    return "\n\n".join(partes)


def _modelo_gratuito() -> str:
    arq = RAIZ / "catalogo" / "modelos.json"
    dados = json.loads(arq.read_text(encoding="utf-8"))
    modelos = dados.get("modelos", [])
    if not modelos:
        raise RuntimeError("catálogo de modelos vazio; rode catalogo/atualizar.py")
    return modelos[0]["id"]


def _chamar_modelo(pedido: str) -> str:
    chave = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not chave:
        return ("Ainda não tenho uma chave de modelo configurada no repositório "
                "(secret OPENROUTER_API_KEY). Adicione o secret e rode de novo.")
    corpo = json.dumps({
        "model": _modelo_gratuito(),
        "messages": [
            {"role": "system", "content": _instrucoes()},
            {"role": "user", "content": pedido},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        CHAT_URL,
        data=corpo,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {chave}"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        dados = json.load(resp)
    return dados["choices"][0]["message"]["content"].strip()


def responder(pedido: str) -> str:
    try:
        if decidir(pedido) == "local":
            return ("Isso é uma tarefa local (alarme, lembrete ou mensagem agendada). "
                    "Quem resolve é o próprio celular.")
        return _chamar_modelo(pedido)
    except Exception as erro:  # o app precisa sempre receber uma resposta
        return f"Não consegui gerar a resposta agora: {erro}"


if __name__ == "__main__":
    texto = responder(os.environ.get("PEDIDO", "").strip() or "(pedido vazio)")
    SAIDA.write_text(texto, encoding="utf-8")
    print(texto)
