"""Etapa 7: números agregados do relatório, calculados a partir dos CSVs de resultados.

Uso: python experimentos/scripts/resumir.py
Saída: resultados/resumo_relatorio.json. Lê só arquivos de resultados/ (sem texto dos TCCs).
"""
import csv
import json
from collections import defaultdict
from statistics import mean

from comum import RESULTADOS


def ler(nome):
    with open(RESULTADOS / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def r4(x):
    return round(x, 4)


seg = ler("segmentacao.csv")
segmentacao = {
    "sugestoes_mantidas": sum(int(l["sugestoes_mantidas"]) for l in seg),
    "segmentos": sum(int(l["segmentos"]) for l in seg),
    "elementos_encontrados": sum(int(l["elementos_intro_encontrados"]) for l in seg),
    "elementos_usados": sum(int(l["elementos_intro_usados"]) for l in seg),
}
segmentacao["taxa_acerto"] = r4(segmentacao["sugestoes_mantidas"] / segmentacao["segmentos"])

por_secao = defaultdict(list)
for l in ler("cobertura.csv"):
    por_secao[l["secao"]].append(float(l["proporcao_sem_blocos"]))
cobertura = {s: {"n": len(v), "media": r4(mean(v)), "minimo": min(v), "maximo": max(v)} for s, v in por_secao.items()}

classificacao_original = {l["codigo"]: l["classificacao"] for l in ler("igc_pares.csv")}
troca = ler("troca_conclusao.csv")
quedas_prob = [float(l["prob_conc_antes"]) - float(l["prob_conc_depois"]) for l in troca if l["prob_conc_antes"]]
quedas_res = [float(l["res_conc_antes"]) - float(l["res_conc_depois"]) for l in troca]
troca_resumo = {
    "combinacoes": len(troca),
    "igc_original_media": r4(mean(float(l["igc_original"]) for l in troca)),
    "igc_troca_media": r4(mean(float(l["igc_troca"]) for l in troca)),
    "queda_igc_media": r4(mean(float(l["igc_original"]) - float(l["igc_troca"]) for l in troca)),
    "trocas_com_queda_do_igc": sum(float(l["igc_troca"]) < float(l["igc_original"]) for l in troca),
    "trocas_com_mudanca_de_classificacao": sum(l["classificacao_troca"] != classificacao_original[l["x"]] for l in troca),
    "prob_conc_n": len(quedas_prob),
    "prob_conc_queda_media": r4(mean(quedas_prob)),
    "res_conc_n": len(quedas_res),
    "res_conc_queda_media": r4(mean(quedas_res)),
    "trocas_com_trechos_criticos": sum(int(l["trechos_criticos_depois"]) > 0 for l in troca),
    "trechos_criticos_originais": sum(int(l["trechos_criticos_antes"]) > 0 for l in troca),
}

saida = {"segmentacao": segmentacao, "cobertura": cobertura, "troca_conclusao": troca_resumo}
(RESULTADOS / "resumo_relatorio.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(saida, ensure_ascii=False, indent=2))
