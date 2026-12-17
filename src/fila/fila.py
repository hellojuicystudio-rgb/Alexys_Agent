"""Fila de pedidos pendentes, para enviar quando a internet voltar."""
import json
from pathlib import Path

ARQUIVO = Path("fila.json")


def adicionar(pedido: str) -> None:
    fila = json.loads(ARQUIVO.read_text()) if ARQUIVO.exists() else []
    fila.append(pedido)
    ARQUIVO.write_text(json.dumps(fila, ensure_ascii=False, indent=2))


def pendentes() -> list[str]:
    return json.loads(ARQUIVO.read_text()) if ARQUIVO.exists() else []
