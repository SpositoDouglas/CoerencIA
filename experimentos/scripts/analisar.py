"""Etapas 6h e 6i: análise de cada TCC com o mapeamento confirmado, no rigor Médio.

Uso:
  python experimentos/scripts/analisar.py                      # 6h: todos os TCCs confirmados, local e com Gemini
  python experimentos/scripts/analisar.py --troca ALVO DOADOR  # 6i: Conclusão de ALVO trocada pela de DOADOR

Saídas em resultados/: analise_<tcc>_local.json, analise_<tcc>_gemini.json (se houver chave)
e analise_<alvo>_conclusao_de_<doador>.json. Os tempos são medidos por este script.
"""
import argparse
import copy
import time

from comum import RESULTADOS, RIGOR, TCCS, api_key, config, engine, ler_json, montar_secoes, salvar_json, tccs_confirmados

import main  # _attach_gemini_report, o mesmo usado pela rota /api/analyze-mapped


def analisar(secoes, montagem):
    inicio = time.perf_counter()
    resultado = engine.analyze_sections(
        secoes, config(), referencial=montagem["referencial"], origem_secoes=montagem["origem_secoes"]
    )
    return resultado, time.perf_counter() - inicio


def rodar_6h(tcc, chave):
    montagem = montar_secoes(tcc)
    resultado, tempo_analise = analisar(montagem["sections"], montagem)
    tempo_conversao = ler_json(TCCS / f"{tcc}.segmentos.json")["tempo_conversao_s"]
    resultado["tempos_experimento_s"] = {
        "conversao": tempo_conversao,
        "analise_sbert": round(tempo_analise, 2),
        "total": round(tempo_conversao + tempo_analise, 2),
    }
    salvar_json(RESULTADOS / f"analise_{tcc}_local.json", resultado)
    print(f"{tcc} local: IGC {resultado['painel_geral']['igc']} ({resultado['painel_geral']['classificacao']})")

    if chave:
        com_ia = copy.deepcopy(resultado)
        inicio = time.perf_counter()
        main._attach_gemini_report(com_ia, montagem["sections"], RIGOR, chave)
        tempo_gemini = time.perf_counter() - inicio
        com_ia["tempos_experimento_s"]["gemini"] = round(tempo_gemini, 2)
        com_ia["tempos_experimento_s"]["total"] = round(tempo_conversao + tempo_analise + tempo_gemini, 2)
        salvar_json(RESULTADOS / f"analise_{tcc}_gemini.json", com_ia)
        print(f"{tcc} gemini: {'relatório gerado' if com_ia.get('gemini_report') else 'erro: ' + str(com_ia.get('gemini_erro'))}")


def rodar_6i(alvo, doador):
    montagem = montar_secoes(alvo)
    secoes = dict(montagem["sections"], conclusao=montar_secoes(doador)["sections"]["conclusao"])
    resultado, _ = analisar(secoes, montagem)
    resultado["experimento"] = {"tcc": alvo, "conclusao_de": doador}
    salvar_json(RESULTADOS / f"analise_{alvo}_conclusao_de_{doador}.json", resultado)
    print(f"{alvo} com a Conclusão de {doador}: IGC {resultado['painel_geral']['igc']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--troca", nargs=2, metavar=("ALVO", "DOADOR"))
    args = parser.parse_args()
    engine._load_model(engine.DEFAULT_MODEL)  # carrega antes, para o tempo de análise não incluir a carga do modelo
    if args.troca:
        rodar_6i(*args.troca)
    else:
        chave = api_key()
        for tcc in tccs_confirmados():
            rodar_6h(tcc, chave)
