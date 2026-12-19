"""Responde pedidos do app em três modos:

- resposta: conversa direta. Pedidos locais (alarme, lembrete, mensagem agendada) são do celular.
- plano: gera o plano do projeto para aprovação no celular. Não executa nada.
- execucao: executa o plano já aprovado e entrega o resultado.

Sempre grava resposta.txt e nunca falha: qualquer erro vira texto na resposta.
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
# Erros que indicam "tente outro modelo": limite de uso, modelo indisponível ou sobrecarregado.
CODIGOS_PARA_TROCAR = {408, 429, 500, 502, 503, 504}

INSTRUCAO = {
    "resposta": "Responda em português, de forma direta e curta.",
    "plano": (
        "Primeiro decida o tipo do pedido. Se for só uma pergunta, conversa ou algo simples de responder, "
        "comece a resposta com a linha exata 'TIPO: conversa' e depois responda de forma direta e curta. "
        "Se for pedido de projeto (criar, desenvolver ou construir algo), comece com a linha exata 'TIPO: projeto' "
        "e depois escreva um plano em português com as seções em markdown '## O que será feito', "
        "'## O que precisa' (contas, chaves, decisões pendentes) e '## O que vai mostrar'. "
        "Não execute nada: só descreva o plano para aprovação."
    ),
    "execucao": (
        "Você é a equipe de desenvolvimento. Execute o plano aprovado abaixo e entregue em português: "
        "o que foi feito e o conteúdo principal pronto para uso (código ou texto completo)."
    ),
}


def _arquivo(caminho: str) -> str:
    arq = RAIZ / caminho
    return arq.read_text(encoding="utf-8") if arq.exists() else ""


def _instrucoes(modo: str) -> str:
    partes = [_arquivo("orquestrador/soul.md"), _arquivo("orquestrador/AGENTS.md"), INSTRUCAO[modo]]
    return "\n\n".join(p for p in partes if p.strip())


def _modelos_gratuitos() -> list[str]:
    dados = json.loads((RAIZ / "catalogo" / "modelos.json").read_text(encoding="utf-8"))
    ids = [m["id"] for m in dados.get("modelos", []) if m.get("id")]
    if not ids:
        raise RuntimeError("catálogo de modelos vazio; rode catalogo/atualizar.py")
    return ids


def _chamar_um_modelo(modelo: str, chave: str, sistema: str, usuario: str) -> str:
    corpo = json.dumps({
        "model": modelo,
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": usuario},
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


def _chamar_modelo(modo: str, usuario: str) -> str:
    chave = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not chave:
        return ("Ainda não tenho uma chave de modelo configurada no repositório "
                "(secret OPENROUTER_API_KEY).")
    erros = []
    for modelo in _modelos_gratuitos()[:MAX_TENTATIVAS]:
        try:
            return _chamar_um_modelo(modelo, chave, _instrucoes(modo), usuario)
        except urllib.error.HTTPError as erro:
            if erro.code not in CODIGOS_PARA_TROCAR:
                raise
            erros.append(f"{modelo}: HTTP {erro.code}")
        except (urllib.error.URLError, TimeoutError) as erro:
            erros.append(f"{modelo}: {erro}")
        time.sleep(PAUSA_SEGUNDOS)
    raise RuntimeError("todos os modelos gratuitos estão indisponíveis agora (" + "; ".join(erros) + ")")


def _garantir_tipo(texto: str) -> str:
    """Garante a linha 'TIPO: ...' no começo. Sem ela, trata como projeto (o caminho seguro)."""
    primeira = texto.lstrip().split("\n", 1)[0].strip().lower()
    if primeira.startswith("tipo:"):
        return texto.lstrip()
    return "TIPO: projeto\n" + texto


def responder(pedido: str, modo: str = "resposta", plano: str = "") -> str:
    try:
        if modo == "resposta" and decidir(pedido) == "local":
            return ("Isso é uma tarefa local (alarme, lembrete ou mensagem agendada). "
                    "Quem resolve é o próprio celular.")
        if modo == "execucao":
            usuario = f"PEDIDO:\n{pedido}\n\nPLANO APROVADO:\n{plano}"
        else:
            usuario = pedido
        texto = _chamar_modelo(modo, usuario)
        return _garantir_tipo(texto) if modo == "plano" else texto
    except Exception as erro:  # o app sempre precisa receber uma resposta
        if modo == "plano":
            return f"TIPO: conversa\nNão consegui gerar agora: {erro}"
        return f"Não consegui gerar a resposta agora: {erro}"


if __name__ == "__main__":
    modo = os.environ.get("MODO", "resposta").strip() or "resposta"
    if modo not in INSTRUCAO:
        modo = "resposta"
    texto = responder(
        os.environ.get("PEDIDO", "").strip() or "(pedido vazio)",
        modo,
        os.environ.get("PLANO", "").strip(),
    )
    SAIDA.write_text(texto, encoding="utf-8")
    print(texto)
