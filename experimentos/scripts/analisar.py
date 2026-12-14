"""Etapa 3: análise de cada TCC pela rota /api/analyze-mapped, sem IA, nos três níveis de rigor.

Uso: python experimentos/scripts/analisar.py (depois de confirmar.py)

Resultados (sem texto dos TCCs): igc_pares.csv e trechos_criticos.csv (rigor Médio), cobertura.csv e igc_rigor.csv.
Respostas completas e texto dos trechos críticos: privado/analises/ e privado/trechos_criticos.json.
"""
from comum import PRIVADO, RESULTADOS, engine, cliente, ler_json, salvar_csv, salvar_json, tccs

RIGORES = ["Baixo", "Médio", "Alto"]
CURTO = {
    "Introdução ↔ Objetivos": "intro_obj",
    "Objetivos ↔ Metodologia": "obj_met",
    "Objetivos ↔ Resultados": "obj_res",
    "Problema ↔ Conclusão": "prob_conc",
    "Resultados ↔ Conclusão": "res_conc",
}
FAIXA = {"coerencia-forte": "forte", "coerencia-moderada": "moderada", "coerencia-fraca": "fraca"}


def analisar(codigo: str, rigor: str) -> dict:
    extracao = ler_json(PRIVADO / "extracao" / f"TCC_{codigo}.json")
    mapa = ler_json(PRIVADO / "mapeamentos" / f"TCC_{codigo}.json")
    assert mapa["confirmado"]
    resposta = cliente.post("/api/analyze-mapped", json={
        "segments": extracao["segments"],
        "user_mapping": mapa["user_mapping"],
        "intro_elementos": mapa["intro_elementos"],
        "rigor": rigor,
        "use_gemini": False,
    })
    resposta.raise_for_status()
    resultado = resposta.json()
    assert "gemini_report" not in resultado and "gemini_erro" not in resultado
    salvar_json(PRIVADO / "analises" / f"TCC_{codigo}_{rigor}.json", resultado)
    return resultado


if __name__ == "__main__":
    igc_pares, cobertura, criticos, criticos_texto, igc_rigor = [], [], [], [], []
    for tcc in tccs():
        codigo = tcc["codigo"]
        por_rigor = {rigor: analisar(codigo, rigor) for rigor in RIGORES}
        medio = por_rigor["Médio"]
        painel = medio["painel_geral"]

        linha = {
            "codigo": f"TCC {codigo}",
            "igc": painel["igc"],
            "classificacao": painel["classificacao"],
            "pares_no_igc": painel["pares_avaliados"],
            "pares_fora_do_igc": painel["pares_fora_do_igc"],
            "pares_nao_avaliados": painel["pares_ignorados"],
        }
        matriz = {r["par"]: r for r in medio["matriz_similaridade"]}
        for _, _, rotulo in engine.MANDATORY_PAIRS:
            r = matriz.get(rotulo)
            linha[f"{CURTO[rotulo]}_similaridade"] = r["similaridade"] if r else ""
            linha[f"{CURTO[rotulo]}_faixa"] = FAIXA[r["classe_css"]] if r else "não avaliado"
            linha[f"{CURTO[rotulo]}_fora_do_igc"] = ("sim" if r["fora_do_igc"] else "não") if r else ""
        igc_pares.append(linha)

        for secao, c in medio["cobertura_secoes"].items():
            cobertura.append({"codigo": f"TCC {codigo}", "secao": secao, **c})

        for t in medio["trechos_criticos"]:
            criticos.append({"codigo": f"TCC {codigo}", "par": t["par"], "similaridade_par": t["score_par"],
                             "similaridade_trecho": t["score_trecho"]})
            criticos_texto.append({"codigo": codigo, **t})

        similaridades = {
            rigor: [(r["par"], r["similaridade"]) for r in res["matriz_similaridade"]]
            for rigor, res in por_rigor.items()
        }
        iguais = similaridades["Baixo"] == similaridades["Médio"] == similaridades["Alto"]
        igc_rigor.append({
            "codigo": f"TCC {codigo}",
            "igc": painel["igc"],
            **{f"classificacao_{r.lower().replace('é', 'e')}": por_rigor[r]["painel_geral"]["classificacao"] for r in RIGORES},
            "igc_igual_nos_tres_niveis": "sim" if len({por_rigor[r]["painel_geral"]["igc"] for r in RIGORES}) == 1 else "não",
            "similaridades_iguais_nos_tres_niveis": "sim" if iguais else "não",
        })
        print(f"TCC {codigo}: IGC {painel['igc']} ({painel['classificacao']}), "
              f"{len(medio['trechos_criticos'])} trecho(s) crítico(s), similaridades iguais nos 3 níveis: {iguais}")

    salvar_csv(RESULTADOS / "igc_pares.csv", igc_pares)
    salvar_csv(RESULTADOS / "cobertura.csv", cobertura)
    salvar_csv(RESULTADOS / "igc_rigor.csv", igc_rigor)
    if criticos:
        salvar_csv(RESULTADOS / "trechos_criticos.csv", criticos)
    else:
        (RESULTADOS / "trechos_criticos.csv").write_text(
            "codigo,par,similaridade_par,similaridade_trecho\n", encoding="utf-8")
    salvar_json(PRIVADO / "trechos_criticos.json", criticos_texto)
