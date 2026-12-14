"""Etapa 6k: taxa de acerto da sugestão de categoria, a partir das planilhas preenchidas pelo Douglas.

Uso: python experimentos/scripts/acerto_segmentacao.py
Lê resultados/segmentacao_<tcc>.csv (coluna categoria_correta preenchida) e grava resultados/acerto_segmentacao.json.
Sugestão vazia conta como "ignorar", como na montagem das seções (segmento sem categoria não entra na análise).
"""
import csv
from collections import Counter

from comum import CATEGORIAS, RESULTADOS, salvar_json


def taxa(linhas, coluna):
    acertos = sum((l[coluna] or "ignorar") == l["categoria_correta"] for l in linhas)
    erros = Counter(((l[coluna] or "ignorar"), l["categoria_correta"]) for l in linhas
                    if (l[coluna] or "ignorar") != l["categoria_correta"])
    return {
        "acertos": acertos,
        "total": len(linhas),
        "taxa": round(acertos / len(linhas), 4) if linhas else None,
        "erros": [{"sugerido": s, "correto": c, "quantidade": n} for (s, c), n in erros.most_common()],
    }


if __name__ == "__main__":
    saida, todas, todas_ia = {}, [], []
    for arquivo in sorted(RESULTADOS.glob("segmentacao_*.csv")):
        tcc = arquivo.stem.removeprefix("segmentacao_")
        linhas = list(csv.DictReader(arquivo.open(encoding="utf-8")))
        if not linhas or not all(l["categoria_correta"].strip() for l in linhas):
            print(f"{tcc}: categoria_correta incompleta, pulando")
            continue
        invalidas = {l["categoria_correta"] for l in linhas} - set(CATEGORIAS)
        if invalidas:
            raise SystemExit(f"{tcc}: categorias inválidas {invalidas}; use {CATEGORIAS}")
        com_ia = any(l["sugerido_ia"] for l in linhas)
        saida[tcc] = {"local": taxa(linhas, "sugerido_local"), "ia": taxa(linhas, "sugerido_ia") if com_ia else None}
        todas += linhas
        todas_ia += linhas if com_ia else []
        print(f"{tcc}: local {saida[tcc]['local']['taxa']}, IA {saida[tcc]['ia'] and saida[tcc]['ia']['taxa']}")
    if todas:
        saida["todos"] = {
            "local": taxa(todas, "sugerido_local"),
            "ia": taxa(todas_ia, "sugerido_ia") if todas_ia else None,
        }
    salvar_json(RESULTADOS / "acerto_segmentacao.json", saida)
