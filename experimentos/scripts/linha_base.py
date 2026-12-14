"""Etapa 6j: similaridade de cada par estratégico entre seções de TCCs diferentes.

Uso: python experimentos/scripts/linha_base.py  (depois de analisar.py)

Para cada par (X, Y) de MANDATORY_PAIRS, compara a seção X de um TCC com a seção Y de outro,
em todas as combinações ordenadas de TCCs diferentes. Os vetores são calculados por
_section_embeddings, o mesmo cálculo da análise (blocos e média ponderada).
Saída: resultados/linha_base.json.
"""
import numpy as np

from comum import RESULTADOS, engine, ler_json, montar_secoes, salvar_json, tccs_confirmados

FAIXAS = {"Forte alinhamento": "forte", "Alinhamento moderado": "moderada", "Alinhamento fraco": "fraca"}


def vetores(tcc, modelo):
    secoes = montar_secoes(tcc)["sections"]
    chaves = [k for k in engine.SECTIONS_ORDER if secoes.get(k, "").strip()]
    matriz, _ = engine._section_embeddings(modelo, [secoes[k] for k in chaves])
    return dict(zip(chaves, matriz))


if __name__ == "__main__":
    tccs = tccs_confirmados()
    modelo = engine._load_model(engine.DEFAULT_MODEL)
    por_tcc = {tcc: vetores(tcc, modelo) for tcc in tccs}

    saida = {"tccs": tccs, "pares": []}
    for x, y, rotulo in engine.MANDATORY_PAIRS:
        valores = [
            {"tcc_x": a, "tcc_y": b, "similaridade": round(engine._cosine_sim(por_tcc[a][x], por_tcc[b][y]), 4)}
            for a in tccs for b in tccs
            if a != b and x in por_tcc[a] and y in por_tcc[b]
        ]
        sims = np.array([v["similaridade"] for v in valores])
        mesmo_tcc = {}
        for tcc in tccs:
            linha = next((r for r in ler_json(RESULTADOS / f"analise_{tcc}_local.json")["matriz_similaridade"]
                          if r["par"] == rotulo), None)
            mesmo_tcc[tcc] = linha and {"similaridade": linha["similaridade"], "fora_do_igc": linha["fora_do_igc"]}
        faixas = {
            rigor: {
                faixa: round(float(np.mean([FAIXAS[engine._semantic_band(s, rigor)[0]] == faixa for s in sims])), 4)
                if len(sims) else None
                for faixa in ("forte", "moderada", "fraca")
            }
            for rigor in engine.RIGOR_THRESHOLDS
        }
        saida["pares"].append({
            "par": rotulo,
            "n": len(sims),
            "media": round(float(sims.mean()), 4) if len(sims) else None,
            "desvio_padrao": round(float(sims.std(ddof=1)), 4) if len(sims) > 1 else None,
            "minimo": round(float(sims.min()), 4) if len(sims) else None,
            "maximo": round(float(sims.max()), 4) if len(sims) else None,
            "proporcao_por_faixa": faixas,
            "mesmo_tcc": mesmo_tcc,
            "comparacoes": valores,
        })
        print(f"{rotulo}: n={len(sims)} média={saida['pares'][-1]['media']}")

    salvar_json(RESULTADOS / "linha_base.json", saida)
