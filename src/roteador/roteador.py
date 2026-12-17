"""Decide se um pedido é resolvido localmente ou delegado.

Regra simples: palavras-chave de tarefas locais (alarme, lembrete, mensagem agendada)
são resolvidas no celular. O resto vai para o orquestrador.
"""
LOCAIS = ("alarme", "lembrete", "agendar mensagem", "mensagem agendada")


def decidir(pedido: str) -> str:
    texto = pedido.lower()
    if any(p in texto for p in LOCAIS):
        return "local"
    return "delegar"
