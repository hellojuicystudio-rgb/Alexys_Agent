"""Gera a resposta do agente para um pedido e grava em resposta.txt.

Pedidos locais (alarme, lembrete, mensagem agendada) são tratados no celular.
Os demais vão para um modelo gratuito do OpenRouter, usando a chave guardada
em Secrets (OPENROUTER_API_KEY). Nunca falha: qualquer erro vira texto na resposta.
"""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from src.roteador.roteador import decidir

RAIZ = Path(__file__).resolve().parents[2]
SAIDA = Path("resposta.txt")
CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_TENTATIVAS = 5
PAUSA_SEGUNDOS = 2


def _instrucoes() -> str:
    partes = []
    for caminho in ("orquestrador/soul.md", "orquestrador/AGENTS.md"):
        arq = RAIZ / caminho
        if arq.exists():
            partes.append(arq.read_text(encoding="utf-8"))
    partes.append("Responda em português, de forma direta e curta.")
    return "\n\n".join(partes)


def _modelos_gratuitos() -> list[str]:
    arq = RAIZ / "catalogo" / "modelos.json"
    dados = json.loads(arq.read_text(encoding="utf-8"))
    ids = [m["id"] for m in dados.get("modelos", []) if m.get("id")]
    if not ids:
        raise RuntimeError("catálogo de modelos vazio; rode catalogo/atualizar.py")
    return ids


# Erros que indicam "tente outro modelo": limite de uso, modelo indisponível ou sobrecarregado.
CODIGOS_PARA_TROCAR = {408, 429, 500, 502, 503, 504}


def _chamar_um_modelo(modelo: str, chave: str, pedido: str) -> str:
    corpo = json.dumps({
        "model": modelo,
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


def _chamar_modelo(pedido: str) -> str:
    chave = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not chave:
        return ("Ainda não tenho uma chave de modelo configurada no repositório "
                "(secret OPENROUTER_API_KEY). Adicione o secret e rode de novo.")

    erros = []
    for modelo in _modelos_gratuitos()[:MAX_TENTATIVAS]:
        try:
            return _chamar_um_modelo(modelo, chave, pedido)
        except urllib.error.HTTPError as erro:
            if erro.code not in CODIGOS_PARA_TROCAR:
                raise
            erros.append(f"{modelo}: HTTP {erro.code}")
            time.sleep(PAUSA_SEGUNDOS)
        except (urllib.error.URLError, TimeoutError) as erro:
            erros.append(f"{modelo}: {erro}")
            time.sleep(PAUSA_SEGUNDOS)
    raise RuntimeError("todos os modelos gratuitos estão indisponíveis agora (" + "; ".join(erros) + ")")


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
