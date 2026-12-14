"""Etapa 4: para cada par ordenado de TCCs diferentes (X, Y), analisa X com a Conclusão de Y. Sem IA, rigor Médio.

Uso: python experimentos/scripts/trocar_conclusao.py (depois de analisar.py)
Saída: resultados/troca_conclusao.csv (sem texto) e privado/troca_conclusao.json (com os trechos críticos).
Usa assemble_sections_from_mapping e analyze_sections do motor, sem reimplementar o cálculo.
"""
from comum import PRIVADO, RESULTADOS, engine, ler_json, salvar_csv, salvar_json, tccs

CONFIG = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", "Médio")


def montar(codigo: str) -> dict:
    extracao = ler_json(PRIVADO / "extracao" / f"TCC_{codigo}.json")
    mapa = ler_json(PRIVADO / "mapeamentos" / f"TCC_{codigo}.json")
    return engine.assemble_sections_from_mapping(extracao["segments"], mapa["user_mapping"], mapa["intro_elementos"])


def analisar(montagem: dict, secoes: dict) -> dict:
    return engine.analyze_sections(
        secoes, CONFIG, referencial=montagem["referencial"], origem_secoes=montagem["origem_secoes"]
    )


def sim(resultado: dict, par: str):
    return next((r["similaridade"] for r in resultado["matriz_similaridade"] if r["par"] == par), "")


if __name__ == "__main__":
    codigos = [t["codigo"] for t in tccs()]
    montagens = {c: montar(c) for c in codigos}
    originais = {c: analisar(montagens[c], montagens[c]["sections"]) for c in codigos}
    for c in codigos:  # o cálculo direto pelo motor tem de coincidir com a rota da Etapa 3
        api = ler_json(PRIVADO / "analises" / f"TCC_{c}_Médio.json")
        assert originais[c]["painel_geral"]["igc"] == api["painel_geral"]["igc"], c

    linhas, privado = [], []
    for x in codigos:
        for y in codigos:
            if x == y:
                continue
            secoes = dict(montagens[x]["sections"], conclusao=montagens[y]["sections"]["conclusao"])
            troca = analisar(montagens[x], secoes)
            antes, depois = originais[x], troca
            linhas.append({
                "x": f"TCC {x}",
                "conclusao_de": f"TCC {y}",
                "igc_original": antes["painel_geral"]["igc"],
                "igc_troca": depois["painel_geral"]["igc"],
                "classificacao_troca": depois["painel_geral"]["classificacao"],
                "prob_conc_antes": sim(antes, "Problema ↔ Conclusão"),
                "prob_conc_depois": sim(depois, "Problema ↔ Conclusão"),
                "res_conc_antes": sim(antes, "Resultados ↔ Conclusão"),
                "res_conc_depois": sim(depois, "Resultados ↔ Conclusão"),
                "trechos_criticos_antes": len(antes["trechos_criticos"]),
                "trechos_criticos_depois": len(depois["trechos_criticos"]),
                "pares_com_trecho_critico": "; ".join(t["par"] for t in depois["trechos_criticos"]),
            })
            privado.append({"x": x, "conclusao_de": y, "trechos_criticos": depois["trechos_criticos"]})
            print(f"TCC {x} com a Conclusão de TCC {y}: IGC {antes['painel_geral']['igc']} -> {depois['painel_geral']['igc']}")

    salvar_csv(RESULTADOS / "troca_conclusao.csv", linhas)
    salvar_json(PRIVADO / "troca_conclusao.json", privado)
