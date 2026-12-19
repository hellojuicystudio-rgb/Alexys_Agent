"""Atualiza catalogo/modelos-locais.json: modelos leves que podem rodar no celular.

Consulta a API pública do Hugging Face (sem chave). Mantém só arquivos .task ou .tflite
(formatos do MediaPipe) com até 1 GB, do menor para o maior. Sem IA.
"""
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://huggingface.co/api"
SAIDA = Path(__file__).parent / "modelos-locais.json"
BUSCAS = ["gemma", "qwen", "phi", "smollm"]
LIMITE_POR_BUSCA = 30
TAMANHO_MAXIMO = 1_000_000_000  # 1 GB: leve o bastante para o celular
EXTENSOES = (".task", ".tflite")


def _get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "alexys-agent"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def buscar_ids() -> list[str]:
    ids: list[str] = []
    for termo in BUSCAS:
        consulta = urllib.parse.urlencode({"search": termo, "limit": LIMITE_POR_BUSCA})
        try:
            for modelo in _get(f"{API}/models?{consulta}"):
                mid = modelo.get("id")
                if mid and mid not in ids:
                    ids.append(mid)
        except Exception as erro:
            print(f"busca '{termo}' falhou: {erro}")
        time.sleep(0.5)
    return ids


def arquivos_compativeis(model_id: str) -> list[dict]:
    dados = _get(f"{API}/models/{model_id}?blobs=true")
    saida = []
    for arq in dados.get("siblings", []):
        nome = arq.get("rfilename", "")
        tamanho = arq.get("size") or 0
        if nome.endswith(EXTENSOES) and 0 < tamanho <= TAMANHO_MAXIMO:
            saida.append({
                "id": model_id,
                "arquivo": nome,
                "url": f"https://huggingface.co/{model_id}/resolve/main/{nome}",
                "tamanho_bytes": tamanho,
            })
    return saida


def main() -> None:
    encontrados: list[dict] = []
    for model_id in buscar_ids():
        try:
            encontrados += arquivos_compativeis(model_id)
        except Exception as erro:
            print(f"{model_id}: {erro}")
        time.sleep(0.3)
    encontrados.sort(key=lambda m: m["tamanho_bytes"])
    dados = {
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "fonte": API,
        "modelos": encontrados,
    }
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(encontrados)} modelos locais compatíveis gravados em {SAIDA.name}")


if __name__ == "__main__":
    main()
