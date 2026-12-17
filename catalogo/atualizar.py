"""Atualiza catalogo/modelos.json a partir da API pública do OpenRouter.

Sem IA: só lê a lista pública e filtra os modelos gratuitos (sufixo ':free').
Não usa chave de API.
"""
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://openrouter.ai/api/v1/models"
SAIDA = Path(__file__).parent / "modelos.json"


def buscar_modelos() -> list[dict]:
    with urllib.request.urlopen(URL, timeout=30) as resp:
        return json.load(resp).get("data", [])


def filtrar_gratuitos(modelos: list[dict]) -> list[dict]:
    gratuitos = []
    for m in modelos:
        if not str(m.get("id", "")).endswith(":free"):
            continue
        gratuitos.append({
            "id": m["id"],
            "nome": m.get("name", m["id"]),
            "contexto": m.get("context_length"),
        })
    return sorted(gratuitos, key=lambda x: x["id"])


def main() -> None:
    gratuitos = filtrar_gratuitos(buscar_modelos())
    dados = {
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "fonte": URL,
        "modelos": gratuitos,
    }
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(gratuitos)} modelos gratuitos gravados em {SAIDA.name}")


if __name__ == "__main__":
    main()
