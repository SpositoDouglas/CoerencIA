"""Converte os PDFs de experimentos/tccs/ e gera, para cada TCC, a sugestão de mapeamento e a planilha da segmentação.

Uso: python experimentos/scripts/preparar.py

Para cada TCC (nome do arquivo sem extensão, normalizado):
- tccs/<tcc>.segmentos.json: segmentos extraídos (fica fora do git, pois contém o texto do TCC);
- resultados/mapeamento_<tcc>_sugerido.json: sugestão automática, nunca editada;
- resultados/mapeamento_<tcc>.json: cópia para o Douglas conferir; ao terminar, marcar "confirmado": true;
- resultados/segmentacao_<tcc>.csv: planilha da etapa 6k, com a coluna categoria_correta vazia.
TCCs já preparados são pulados, para não sobrescrever um mapeamento em revisão.
"""
import copy
import csv
import time

from comum import RESULTADOS, TCCS, api_key, engine, salvar_json, slug
from document_converter import convert_document_to_markdown


def intro_elementos(segmentos, chave):
    texto = "\n\n".join(s["content"] for s in segmentos if s.get("sugerido") == "introducao" and s.get("content"))
    return engine.analyze_intro_elements(texto, chave) if texto.strip() else []


def preparar(pdf):
    tcc = slug(pdf.stem)
    if (RESULTADOS / f"mapeamento_{tcc}.json").exists():
        print(f"{tcc}: já preparado, pulando")
        return

    inicio = time.perf_counter()
    markdown = convert_document_to_markdown(pdf.name, pdf.read_bytes())
    tempo_conversao = time.perf_counter() - inicio

    segmentos = engine.detect_document_segments(engine._clean_docling_markdown(markdown))
    chave = api_key()
    segmentos_ia = engine.propose_section_mapping_with_ai(copy.deepcopy(segmentos), chave) if chave else None

    salvar_json(TCCS / f"{tcc}.segmentos.json", {
        "arquivo": pdf.name,
        "tempo_conversao_s": round(tempo_conversao, 2),
        "segments": segmentos,
        "markdown": markdown,
    })

    linhas = [
        {
            "indice": i,
            "titulo": s.get("heading") or "",
            "inicio": (s.get("content") or "")[:120],
            "sugerido_local": s.get("sugerido") or "",
            "sugerido_ia": (segmentos_ia[i].get("sugerido") or "") if segmentos_ia else "",
        }
        for i, s in enumerate(segmentos)
    ]
    sugestao = {
        "tcc": tcc,
        "arquivo": pdf.name,
        "categorias_validas": [*engine.MAPPABLE_SECTIONS, "ignorar"],
        # Ponto de partida da revisão: a sugestão da IA, se houver, senão a das regras locais.
        "segmentos": [{**l, "categoria": l["sugerido_ia"] or l["sugerido_local"] or "ignorar"} for l in linhas],
        "intro_elementos_local": intro_elementos(segmentos, None),
        "intro_elementos_ia": intro_elementos(segmentos_ia, chave) if segmentos_ia else None,
    }
    salvar_json(RESULTADOS / f"mapeamento_{tcc}_sugerido.json", sugestao)

    para_revisar = {
        "tcc": tcc,
        "confirmado": False,
        "instrucoes": (
            "Corrija 'categoria' de cada segmento (uma de categorias_validas) e o campo 'usar' "
            "dos elementos da Introdução. Ao terminar, troque 'confirmado' para true."
        ),
        "categorias_validas": sugestao["categorias_validas"],
        "segmentos": sugestao["segmentos"],
        "intro_elementos": sugestao["intro_elementos_ia"] or sugestao["intro_elementos_local"],
    }
    salvar_json(RESULTADOS / f"mapeamento_{tcc}.json", para_revisar)

    with open(RESULTADOS / f"segmentacao_{tcc}.csv", "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=[*linhas[0].keys(), "categoria_correta"] if linhas else ["indice"])
        escritor.writeheader()
        escritor.writerows({**l, "categoria_correta": ""} for l in linhas)

    print(f"{tcc}: {len(segmentos)} segmentos, conversão em {tempo_conversao:.1f} s, IA: {'sim' if chave else 'não'}")


if __name__ == "__main__":
    pdfs = sorted(TCCS.glob("*.pdf")) + sorted(TCCS.glob("*.docx"))
    if not pdfs:
        print(f"Nenhum PDF ou DOCX em {TCCS}")
    for pdf in pdfs:
        preparar(pdf)
