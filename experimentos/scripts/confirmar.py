"""Etapa 2, parte 2: aplica a revisão do usuário e grava os mapeamentos confirmados e segmentacao.csv.

Uso: python experimentos/scripts/confirmar.py (depois de extrair.py)

Revisão do usuário em 14/12/2026: todos os segmentos foram confirmados como sugeridos pelas regras
locais (nenhuma correção). Elementos da Introdução marcados para uso, pelo índice em intro_elementos:
"""
from comum import PRIVADO, RESULTADOS, ler_json, salvar_csv, salvar_json, tccs

CORRECOES_SEGMENTOS: dict[str, dict[str, str]] = {}  # {"A": {"3": "resultados"}}: nenhuma correção
ELEMENTOS_USADOS = {"A": [6, 7], "B": [0, 1], "C": [2], "D": [3], "E": [8, 9, 10]}

linhas = []
for tcc in tccs():
    codigo = tcc["codigo"]
    extracao = ler_json(PRIVADO / "extracao" / f"TCC_{codigo}.json")
    # Segmento sem sugestão não entra na análise, como "ignorar" (assemble_sections_from_mapping pula os dois).
    sugerido = {str(i): s.get("sugerido") or "ignorar" for i, s in enumerate(extracao["segments"])}
    confirmado = {**sugerido, **CORRECOES_SEGMENTOS.get(codigo, {})}
    elementos = [
        {**e, "usar": i in ELEMENTOS_USADOS[codigo]} for i, e in enumerate(extracao["intro_elementos"])
    ]
    salvar_json(PRIVADO / "mapeamentos" / f"TCC_{codigo}.json", {
        "codigo": codigo,
        "confirmado": True,
        "user_mapping": confirmado,
        "intro_elementos": elementos,
    })

    trocas = [(sugerido[k], confirmado[k]) for k in sugerido if sugerido[k] != confirmado[k]]
    linhas.append({
        "codigo": f"TCC {codigo}",
        "segmentos": len(sugerido),
        "sugestoes_mantidas": len(sugerido) - len(trocas),
        "corrigidas_categoria": sum(c != "ignorar" for _, c in trocas),
        "corrigidas_ignorar": sum(c == "ignorar" for _, c in trocas),
        "elementos_intro_encontrados": len(elementos),
        "elementos_intro_usados": sum(e["usar"] for e in elementos),
        "secao_propria_problema": "sim" if "problema" in confirmado.values() else "não",
        "secao_propria_objetivos": "sim" if "objetivos" in confirmado.values() else "não",
    })

salvar_csv(RESULTADOS / "segmentacao.csv", linhas)
for linha in linhas:
    print(linha)
