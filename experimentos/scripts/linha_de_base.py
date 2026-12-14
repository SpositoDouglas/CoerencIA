"""Etapa 5: similaridade de cada par estratégico entre seções de TCCs diferentes.

Uso: python experimentos/scripts/linha_de_base.py (depois de analisar.py)

Para cada par (X, Y) de MANDATORY_PAIRS, compara a seção X de um TCC com a seção Y de outro, em todas as
combinações ordenadas em que as duas seções existem. Vetores por _section_embeddings (blocos e média
ponderada, como na análise). Saídas: linha_de_base.csv (cada combinação) e linha_de_base_resumo.csv.
"""
import numpy as np
from trocar_conclusao import montar

from comum import PRIVADO, RESULTADOS, engine, ler_json, salvar_csv, tccs

if __name__ == "__main__":
    codigos = [t["codigo"] for t in tccs()]
    modelo = engine._load_model(engine.DEFAULT_MODEL)
    vetores = {}
    for c in codigos:
        secoes = montar(c)["sections"]
        chaves = [k for k in engine.SECTIONS_ORDER if secoes.get(k, "").strip()]
        matriz, _ = engine._section_embeddings(modelo, [secoes[k] for k in chaves])
        vetores[c] = dict(zip(chaves, matriz))

    combinacoes, resumo = [], []
    for x, y, rotulo in engine.MANDATORY_PAIRS:
        valores = []
        for a in codigos:
            for b in codigos:
                if a != b and x in vetores[a] and y in vetores[b]:
                    s = round(engine._cosine_sim(vetores[a][x], vetores[b][y]), 4)
                    valores.append(s)
                    combinacoes.append({"par": rotulo, "tcc_esquerda": f"TCC {a}", "tcc_direita": f"TCC {b}", "similaridade": s})

        dentro = [
            r["similaridade"]
            for c in codigos
            for r in ler_json(PRIVADO / "analises" / f"TCC_{c}_Médio.json")["matriz_similaridade"]
            if r["par"] == rotulo
        ]
        v = np.array(valores)
        resumo.append({
            "par": rotulo,
            "n_entre_tccs": len(v),
            "media_entre_tccs": round(float(v.mean()), 4),
            "desvio_padrao_entre_tccs": round(float(v.std(ddof=1)), 4),
            "minimo_entre_tccs": round(float(v.min()), 4),
            "maximo_entre_tccs": round(float(v.max()), 4),
            "n_mesmo_tcc": len(dentro),
            "media_mesmo_tcc": round(float(np.mean(dentro)), 4),
            "minimo_mesmo_tcc": round(float(np.min(dentro)), 4),
            "maximo_mesmo_tcc": round(float(np.max(dentro)), 4),
        })
        print(resumo[-1])

    salvar_csv(RESULTADOS / "linha_de_base.csv", combinacoes)
    salvar_csv(RESULTADOS / "linha_de_base_resumo.csv", resumo)
