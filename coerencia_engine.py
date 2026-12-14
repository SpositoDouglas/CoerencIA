from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np
from google import genai
from sentence_transformers import SentenceTransformer

# Seções centrais — participam dos embeddings, dos pares estratégicos e do IGC.
SECTIONS_ORDER = [
    "introducao",
    "problema",
    "objetivos",
    "metodologia",
    "resultados",
    "conclusao",
]

# Seções extras — contexto da análise/relatório; não entram nos pares nem no IGC.
EXTRA_SECTIONS = ["referencial"]

SECTION_LABELS = {
    "introducao": "Introdução",
    "problema": "Problema",
    "objetivos": "Objetivos",
    "metodologia": "Metodologia",
    "resultados": "Resultados",
    "conclusao": "Conclusão",
    "referencial": "Referencial Teórico",
}

# Todas as categorias acadêmicas válidas para mapeamento/seleção do usuário.
MAPPABLE_SECTIONS = [*SECTIONS_ORDER, *EXTRA_SECTIONS]

MANDATORY_PAIRS = [
    ("introducao", "objetivos", "Introdução ↔ Objetivos"),
    ("objetivos", "metodologia", "Objetivos ↔ Metodologia"),
    ("objetivos", "resultados", "Objetivos ↔ Resultados"),
    ("problema", "conclusao", "Problema ↔ Conclusão"),
    ("resultados", "conclusao", "Resultados ↔ Conclusão"),
]

RIGOR_THRESHOLDS = {
    "Baixo": {"forte": 0.62, "moderada": 0.44, "critica": 0.44},
    "Médio": {"forte": 0.68, "moderada": 0.50, "critica": 0.50},
    "Alto": {"forte": 0.74, "moderada": 0.56, "critica": 0.56},
}

PAIR_CONTEXT: dict[str, dict[str, str]] = {
    "Introdução ↔ Objetivos": {
        "forte": "Os objetivos estão diretamente ancorados no contexto e na justificativa apresentada na introdução.",
        "moderada": "Os objetivos atendem parcialmente ao cenário introduzido, mas alguns aspectos contextualizados não se refletem claramente nos objetivos declarados.",
        "fraca": "Os objetivos parecem desconectados do contexto e da problemática levantada na introdução. Verifique se os objetivos respondem diretamente ao que foi apresentado.",
    },
    "Objetivos ↔ Metodologia": {
        "forte": "A metodologia cobre os procedimentos necessários para atingir todos os objetivos declarados.",
        "moderada": "A metodologia responde a parte dos objetivos, mas alguns procedimentos podem ser vagos ou ausentes para objetivos específicos.",
        "fraca": "A metodologia não reflete claramente os objetivos. Os procedimentos adotados parecem insuficientes ou desalinhados com o que foi proposto.",
    },
    "Objetivos ↔ Resultados": {
        "forte": "Os resultados demonstram cumprimento dos objetivos, com boa correspondência entre o que foi proposto e o que foi alcançado.",
        "moderada": "Os resultados respondem parcialmente aos objetivos. Alguns objetivos específicos não possuem evidências claras nos resultados apresentados.",
        "fraca": "Os resultados apresentam baixa correspondência com os objetivos. O trabalho pode não ter respondido adequadamente ao que se propôs.",
    },
    "Problema ↔ Conclusão": {
        "forte": "A conclusão responde com clareza ao problema de pesquisa formulado, demonstrando fechamento lógico do trabalho.",
        "moderada": "A conclusão aborda o problema de pesquisa de forma parcial. Aspectos centrais da questão podem não ter resposta explícita nas considerações finais.",
        "fraca": "A conclusão não responde adequadamente ao problema de pesquisa. O fechamento do trabalho parece desconectado da questão central formulada.",
    },
    "Resultados ↔ Conclusão": {
        "forte": "As conclusões são sustentadas pelos resultados apresentados, com boa coerência entre evidências e inferências finais.",
        "moderada": "As conclusões refletem parcialmente os resultados. Algumas inferências podem extrapolar ou subutilizar as evidências apresentadas.",
        "fraca": "As conclusões têm baixa correspondência com os resultados. As inferências finais não estão suficientemente sustentadas pelas evidências do trabalho.",
    },
}

STOPWORDS_PT = {
    "a",
    "o",
    "os",
    "as",
    "de",
    "do",
    "da",
    "dos",
    "das",
    "e",
    "em",
    "no",
    "na",
    "nos",
    "nas",
    "um",
    "uma",
    "para",
    "por",
    "com",
    "sobre",
    "que",
    "se",
    "ao",
    "aos",
    "como",
    "ser",
    "foi",
    "sao",
    "são",
    "dos",
    "das",
    "este",
    "esta",
    "esse",
    "essa",
    "mais",
    "menos",
    "entre",
    "tambem",
    "também",
    "pois",
    "quando",
    "onde",
    "qual",
    "quais",
}

# Regex patterns for cleaning Docling Markdown output
_RE_DOCLING_TABLE_SEP = re.compile(r'^[\|\-\+\=\:\s]+$')
_RE_DOCLING_IMAGE = re.compile(r'^\s*!\[')
_RE_DOCLING_FILE_LINK = re.compile(
    r'^\s*\[.*?\]\([^)]*\.(pdf|png|jpg|jpeg|gif|svg|tiff|webp|bmp)[^)]*\)\s*$',
    re.IGNORECASE,
)


@dataclass
class AnalysisConfig:
    modo_analise: str
    modelo_semantico: str
    nivel_rigor: str
    modelo_customizado: str | None = None


def _normalize_spaces(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\r", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def _strip_accents(text: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFD", text) if unicodedata.category(char) != "Mn")


def _normalize_heading(line: str) -> str:
    lowered = _strip_accents(line.lower())
    lowered = re.sub(r"[^a-z0-9\s]", " ", lowered)
    lowered = re.sub(r"\s+", " ", lowered).strip()
    return lowered


def _section_from_heading(line: str) -> str | None:
    normalized = _normalize_heading(line)
    if not normalized or len(normalized) > 120:
        return None

    mapping = {
        "introducao": [
            "introducao", "contextualizacao", "contexto", "apresentacao",
            "introducao ao tema", "contextualizacao do tema", "contexto e problema",
            "contexto geral", "apresentacao do tema",
        ],
        "problema": [
            "problema", "problema de pesquisa", "questao de pesquisa",
            "questao norteadora", "problematica", "delimitacao do problema",
            "formulacao do problema", "identificacao do problema",
            "questao central", "hipotese", "lacuna", "justificativa",
        ],
        "objetivos": [
            "objetivo", "objetivos", "objetivo geral", "objetivos especificos",
            "objetivos do trabalho", "objetivo da pesquisa", "objetivos da pesquisa",
            "objetivos gerais e especificos", "metas da pesquisa", "finalidade",
            "proposito", "objetivos gerais",
        ],
        "referencial": [
            "referencial teorico", "referencial conceitual", "fundamentacao teorica",
            "revisao de literatura", "revisao da literatura", "revisao bibliografica",
            "base teorica", "embasamento teorico", "marco teorico", "estado da arte",
            "trabalhos relacionados", "trabalhos correlatos", "background",
            "theoretical framework", "literature review", "related work",
            "fundamentacao", "referencial",
        ],
        "metodologia": [
            "metodologia", "metodo", "procedimentos metodologicos", "materiais e metodos",
            "materiais e metodologia", "metodos e tecnicas", "abordagem metodologica",
            "procedimentos", "metodologia de pesquisa", "delineamento metodologico",
            "tipo de pesquisa", "metodologia e tecnicas", "caminho metodologico",
            "percurso metodologico", "estrategia metodologica", "design da pesquisa",
            "tecnicas de pesquisa", "abordagem", "metodos", "metodologia e metodos",
        ],
        "resultados": [
            "resultado", "resultados", "analise dos resultados", "discussao",
            "analise e discussao", "discussao dos resultados", "apresentacao dos resultados",
            "resultados e discussao", "analise de dados", "achados",
            "analise e interpretacao", "dados e resultados", "analise dos dados",
            "resultados obtidos", "resultados e analise", "resultados e discussao",
        ],
        "conclusao": [
            "conclusao", "consideracoes finais", "conclusoes",
            "conclusao e consideracoes finais", "reflexoes finais",
            "consideracoes", "encerramento", "sintese",
            "contribuicoes", "conclusoes e recomendacoes",
            "conclusoes finais", "fechamento", "ultimas consideracoes",
            "consideracoes e conclusoes",
        ],
        "ignorar": [
            "resumo", "abstract", "resumen", "sumario", "sumario executivo",
            "summary", "palavras chave", "keywords", "palavras-chave",
            "referencias", "referencias bibliograficas", "bibliografia",
            "lista de referencias", "agradecimentos", "dedicatoria",
            "anexo", "anexos", "apendice", "apendices",
            "lista de figuras", "lista de tabelas", "lista de abreviaturas",
            "lista de siglas", "epigrafe", "folha de aprovacao",
        ],
    }

    for key, aliases in mapping.items():
        if any(alias in normalized for alias in aliases):
            return key
    return None


def _clean_docling_markdown(text: str) -> str:
    """Remove artefatos não textuais do Markdown do Docling (tabelas, imagens, links binários, lixo)."""
    output: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            output.append("")
            continue
        if _RE_DOCLING_TABLE_SEP.match(stripped):
            continue
        if _RE_DOCLING_IMAGE.match(stripped):
            continue
        if _RE_DOCLING_FILE_LINK.match(stripped):
            continue
        if len(stripped) > 8 and sum(c.isalnum() for c in stripped) / len(stripped) < 0.15:
            continue
        output.append(line)
    return _normalize_spaces("\n".join(output))


def _resolve_model_name(config: AnalysisConfig) -> str:
    if config.modelo_semantico == "Modelo Customizado" and config.modelo_customizado:
        return config.modelo_customizado
    return DEFAULT_MODEL


# Revisão fixa do modelo padrão, para que os resultados não mudem com atualizações no Hugging Face.
DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"


@lru_cache(maxsize=3)
def _load_model(model_name: str) -> Any:
    if model_name == DEFAULT_MODEL:
        return SentenceTransformer(model_name, revision=DEFAULT_MODEL_REVISION)
    return SentenceTransformer(model_name)


def _to_embeddings(model: Any, texts: list[str]) -> np.ndarray:
    return model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)


# Limite de tokens por bloco: o max_seq_length do modelo menos os dois tokens especiais
# de início e fim que o tokenizador acrescenta a cada texto.
_TOKENS_ESPECIAIS = 2


def _count_tokens(tokenizer: Any, text: str) -> int:
    if tokenizer is None:
        return len(text.split())
    return len(tokenizer.tokenize(text))


def _split_into_blocks(text: str, tokenizer: Any, limit: int) -> list[tuple[str, int]]:
    """Divide o texto em blocos de até `limit` tokens, sem cortar frases quando possível.

    Frases são agrupadas em ordem até o limite. Uma frase maior que o limite é dividida
    por palavras. Devolve pares (bloco, número de tokens).
    """
    sentences = [s.strip() for s in re.split(r"(?<=[\.!?])\s+|\n+", text) if s.strip()]
    blocks: list[tuple[str, int]] = []
    current: list[str] = []
    current_tokens = 0

    def _close() -> None:
        nonlocal current, current_tokens
        if current:
            blocks.append((" ".join(current), current_tokens))
        current, current_tokens = [], 0

    for sentence in sentences:
        n = _count_tokens(tokenizer, sentence)
        if n > limit:
            _close()
            for word in sentence.split():
                w = _count_tokens(tokenizer, word)
                if current and current_tokens + w > limit:
                    _close()
                current.append(word)
                current_tokens += w
            _close()
            continue
        if current and current_tokens + n > limit:
            _close()
        current.append(sentence)
        current_tokens += n
    _close()
    return blocks


def _section_embeddings(model: Any, texts: list[str]) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Gera um vetor por seção a partir de todos os seus blocos.

    Cada seção é dividida em blocos que cabem no limite do modelo. O vetor da seção é a
    média dos vetores dos blocos, ponderada pelo número de tokens de cada bloco, e depois
    normalizada. Devolve também a cobertura de cada seção: total de tokens, número de
    blocos e a proporção que entraria no cálculo se a seção fosse enviada inteira ao modelo.
    """
    tokenizer = getattr(model, "tokenizer", None)
    max_len = getattr(model, "max_seq_length", None) or 128
    limit = max(1, max_len - _TOKENS_ESPECIAIS)

    all_blocks: list[str] = []
    spans: list[tuple[int, int, list[int]]] = []
    coverage: list[dict[str, Any]] = []
    for text in texts:
        blocks = _split_into_blocks(text, tokenizer, limit) if text.strip() else []
        if not blocks:
            blocks = [(text, 0)]
        start = len(all_blocks)
        all_blocks.extend(b for b, _ in blocks)
        weights = [n for _, n in blocks]
        spans.append((start, len(all_blocks), weights))
        total = sum(weights)
        coverage.append({
            "tokens": total,
            "blocos": len(blocks) if total else 0,
            "proporcao_sem_blocos": round(min(1.0, limit / total), 4) if total else 0.0,
        })

    block_vectors = _to_embeddings(model, all_blocks)
    vectors = []
    for start, end, weights in spans:
        chunk = np.asarray(block_vectors[start:end], dtype=float)
        w = np.asarray(weights, dtype=float)
        vec = np.average(chunk, axis=0, weights=w) if w.sum() > 0 else chunk.mean(axis=0)
        norm = np.linalg.norm(vec)
        vectors.append(vec / norm if norm > 0 else vec)
    return np.vstack(vectors), coverage


def _cosine_sim(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    return float(np.dot(vec_a, vec_b))


def _split_sentences(text: str) -> list[str]:
    candidates = re.split(r"(?<=[\.!?])\s+|\n+", text)
    cleaned = [item.strip() for item in candidates if len(item.strip()) > 35]
    return cleaned[:40]


def _extract_keywords(text: str, top_k: int = 8) -> list[str]:
    normalized = _strip_accents(text.lower())
    words = re.findall(r"[a-z]{4,}", normalized)
    freq: dict[str, int] = {}
    for word in words:
        if word in STOPWORDS_PT:
            continue
        freq[word] = freq.get(word, 0) + 1
    sorted_words = sorted(freq.items(), key=lambda item: item[1], reverse=True)
    return [word for word, _ in sorted_words[:top_k]]


def _semantic_band(score: float, rigor: str) -> tuple[str, str, str]:
    thresholds = RIGOR_THRESHOLDS.get(rigor, RIGOR_THRESHOLDS["Médio"])
    if score >= thresholds["forte"]:
        return "Forte alinhamento", "Verde", "coerencia-forte"
    if score >= thresholds["moderada"]:
        return "Alinhamento moderado", "Amarelo", "coerencia-moderada"
    return "Alinhamento fraco", "Vermelho", "coerencia-fraca"


def _igc_classification(igc: float, rigor: str) -> str:
    """Classifica o IGC com os mesmos limiares que o nível de rigor aplica aos pares."""
    thresholds = RIGOR_THRESHOLDS.get(rigor, RIGOR_THRESHOLDS["Médio"])
    if igc >= thresholds["forte"]:
        return "Boa coerência estrutural"
    if igc >= thresholds["moderada"]:
        return "Coerência moderada"
    return "Incoerência significativa"


def _generate_pair_explanation(pair_label: str, score: float, rigor: str) -> str:
    thresholds = RIGOR_THRESHOLDS.get(rigor, RIGOR_THRESHOLDS["Médio"])
    if score >= thresholds["forte"]:
        band = "forte"
    elif score >= thresholds["moderada"]:
        band = "moderada"
    else:
        band = "fraca"
    return PAIR_CONTEXT.get(pair_label, {}).get(band, "")


def _critical_excerpt(
    model: Any,
    section_a: str,
    section_b: str,
) -> tuple[str, str, float]:
    sentences_a = _split_sentences(section_a)
    sentences_b = _split_sentences(section_b)
    if not sentences_a or not sentences_b:
        return section_a[:240], section_b[:240], 0.0

    embeddings_a = _to_embeddings(model, sentences_a)
    embeddings_b = _to_embeddings(model, sentences_b)
    similarity_matrix = np.matmul(embeddings_a, embeddings_b.T)

    best_matches = similarity_matrix.max(axis=1)
    lowest_idx = int(np.argmin(best_matches))
    best_b_idx = int(np.argmax(similarity_matrix[lowest_idx]))

    return sentences_a[lowest_idx], sentences_b[best_b_idx], float(best_matches[lowest_idx])


def _build_suggestion(pair_label: str, excerpt_b: str, section_anchor: str) -> str:
    keywords = _extract_keywords(section_anchor)
    missing = [kw for kw in keywords[:5] if kw not in _strip_accents(excerpt_b.lower())]
    missing_text = ", ".join(missing[:3]) if missing else "termos-chave do problema/objetivo"
    return (
        f"⚠ No par {pair_label}, o trecho analisado não cobre com clareza {missing_text}. "
        f"Sugestão: reescreva a seção para conectar explicitamente causa, método e evidência com esses elementos."
    )


def analyze_sections(
    sections: dict[str, str],
    config: AnalysisConfig,
    *,
    referencial: str = "",
    origem_secoes: dict[str, str] | None = None,
) -> dict[str, Any]:
    model_name = _resolve_model_name(config)
    model = _load_model(model_name)

    origem_secoes = origem_secoes or {}

    warnings: list[str] = []
    for section_key in SECTIONS_ORDER:
        if not sections.get(section_key):
            warnings.append(f"Seção '{SECTION_LABELS[section_key]}' não foi encontrada com clareza no documento.")

    section_texts = [sections.get(key, "") or "" for key in SECTIONS_ORDER]
    embeddings, coverage = _section_embeddings(model, section_texts)
    embedding_by_section = {key: embeddings[idx] for idx, key in enumerate(SECTIONS_ORDER)}
    coverage_by_section = {key: coverage[idx] for idx, key in enumerate(SECTIONS_ORDER) if section_texts[idx].strip()}

    matrix_rows: list[dict[str, Any]] = []
    skipped_pairs: list[dict[str, str]] = []
    critical_rows: list[dict[str, Any]] = []

    rigor_cfg = RIGOR_THRESHOLDS.get(config.nivel_rigor, RIGOR_THRESHOLDS["Médio"])

    for left_key, right_key, pair_label in MANDATORY_PAIRS:
        left_text = sections.get(left_key, "")
        right_text = sections.get(right_key, "")

        if not left_text or not right_text:
            ausentes = [SECTION_LABELS[k] for k, t in ((left_key, left_text), (right_key, right_text)) if not t]
            skipped_pairs.append({
                "par": pair_label,
                "motivo": f"Seção ausente: {', '.join(ausentes)}",
            })
            continue

        score = _cosine_sim(embedding_by_section[left_key], embedding_by_section[right_key])
        interpretation, color_label, css_class = _semantic_band(score, config.nivel_rigor)

        # Seção extraída da própria Introdução comparada com a Introdução: a similaridade sai
        # inflada, então o par fica visível na matriz, mas fora da média do IGC.
        extraida = next(
            (k for k in (left_key, right_key) if origem_secoes.get(k) == "introducao"), None
        )
        fora_do_igc = extraida is not None and "introducao" in (left_key, right_key)

        matrix_rows.append(
            {
                "par": pair_label,
                "similaridade": round(score, 4),
                "interpretação": interpretation,
                "faixa": color_label,
                "classe_css": css_class,
                "explicacao": _generate_pair_explanation(pair_label, score, config.nivel_rigor),
                "fora_do_igc": fora_do_igc,
                **({"aviso_igc": (
                    f"A seção {SECTION_LABELS[extraida]} foi montada com trechos da própria Introdução, "
                    f"então este par compara a Introdução com um pedaço dela mesma. "
                    f"A similaridade fica inflada e o par não entra no IGC."
                )} if fora_do_igc else {}),
            }
        )

        if score < rigor_cfg["critica"]:
            excerpt_a, excerpt_b, excerpt_score = _critical_excerpt(model, left_text, right_text)
            suggestion = _build_suggestion(pair_label, excerpt_b, left_text)
            critical_rows.append(
                {
                    "par": pair_label,
                    "score_par": round(score, 4),
                    "score_trecho": round(excerpt_score, 4),
                    "trecho_a": excerpt_a,
                    "trecho_b": excerpt_b,
                    "sugestao": suggestion,
                    "classe_css": "coerencia-fraca",
                }
            )

    scores = [row["similaridade"] for row in matrix_rows if not row["fora_do_igc"]]
    fora_count = len(matrix_rows) - len(scores)
    similarity_mean = float(np.mean(scores)) if scores else 0.0
    # Sem pares não há índice a calcular. O IGC é arredondado antes da classificação para que
    # o valor exibido, a classificação e a cor do painel usem o mesmo número.
    igc = round(similarity_mean, 4) if scores else None
    classification = (
        _igc_classification(igc, config.nivel_rigor) if scores
        else "Avaliação impossível: nenhum par pode entrar no IGC" if matrix_rows
        else "Avaliação impossível: nenhum par possui as duas seções"
    )

    return {
        "painel_geral": {
            "igc": igc,
            "similaridade_media": round(similarity_mean, 4),
            "classificacao": classification,
            "pares_avaliados": len(scores),  # pares que entram no IGC
            "pares_ignorados": len(skipped_pairs),
            "pares_fora_do_igc": fora_count,
            "pares_totais": len(MANDATORY_PAIRS),
            "modo_analise": config.modo_analise,
            "modelo_semantico": config.modelo_semantico,
            "nivel_rigor": config.nivel_rigor,
            "limiares": {"forte": rigor_cfg["forte"], "moderada": rigor_cfg["moderada"]},
            "modelo_embedding": model_name,
        },
        "matriz_similaridade": matrix_rows,
        "pares_nao_avaliados": skipped_pairs,
        "trechos_criticos": critical_rows,
        "cobertura_secoes": coverage_by_section,
        "secoes_extraidas": sections,
        "referencial": referencial,
        "origem_secoes": origem_secoes,
        "avisos": warnings,
    }


def _group_numbered_subsections(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Agrupa subseções numeradas ("3.1 Câncer") no segmento principal anterior de mesmo número."""
    grouped: list[dict[str, Any]] = []
    for seg in segments:
        sub = re.match(r"^(\d{1,2}(?:\.\d{1,2})+)[.)]?\s+(.+)$", seg.get("heading") or "")
        parent = grouped[-1] if grouped else None
        parent_num = re.match(r"^(\d{1,2})[.)]?\s+", parent.get("heading") or "") if parent else None
        if sub and parent_num and sub.group(1).split(".")[0] == parent_num.group(1):
            parent["content"] = _normalize_spaces(
                " ".join(p for p in (parent.get("content", ""), seg.get("heading", ""), seg.get("content", "")) if p)
            )
            parent.setdefault("subsecoes", []).append(
                {"numeracao": sub.group(1), "titulo": sub.group(2).strip()}
            )
        else:
            grouped.append(seg)
    return grouped


def detect_document_segments(text: str) -> list[dict[str, Any]]:
    """Divide o Markdown em pares título+conteúdo para revisão do usuário, agrupando subseções numeradas."""
    segments: list[dict[str, Any]] = []
    current_heading = ""
    current_lines: list[str] = []

    def _flush() -> None:
        content = _normalize_spaces(" ".join(current_lines))
        if current_heading or content:
            auto = _section_from_heading(current_heading) if current_heading else None
            segments.append({
                "heading": current_heading,
                "content": content,
                "sugerido": auto,
            })

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith("#"):
            _flush()
            current_heading = re.sub(r"^#+\s*", "", line).strip()
            current_lines = []
        elif line:
            current_lines.append(line)

    _flush()
    return _group_numbered_subsections(segments)


def propose_section_mapping_with_ai(
    segments: list[dict], api_key: str | None = None
) -> list[dict]:
    """Use Gemini to propose section classification for each detected segment."""
    resolved_key = api_key  # a rota decide o uso da IA; sem chave explícita, só regras locais
    if not resolved_key or not segments:
        return segments

    headings_block = "\n".join(
        f"{i}. [{seg['heading'] or '(sem título)'}] {seg['content'][:180].strip()}"
        for i, seg in enumerate(segments)
    )
    prompt = (
        "Você está analisando a estrutura de um TCC. Classifique cada trecho numerado "
        "em exatamente uma das categorias: introducao, problema, objetivos, referencial, "
        "metodologia, resultados, conclusao, ignorar.\n\n"
        "Classifique como 'referencial' o Referencial Teórico e equivalentes: "
        "Fundamentação Teórica, Revisão de Literatura, Revisão Bibliográfica, Estado da Arte, "
        "Trabalhos Relacionados, Background, Literature Review, Related Work.\n\n"
        "Classifique como 'ignorar' trechos que sejam Resumo, Abstract, Sumário, "
        "Palavras-chave/Keywords, Referências (ou Referências Bibliográficas/Bibliografia), "
        "Agradecimentos, Dedicatória, Epígrafe, Anexos ou Apêndices — esses trechos não "
        "fazem parte do corpo estrutural do trabalho e não devem ser usados na análise.\n\n"
        f"Trechos:\n{headings_block}\n\n"
        "Responda apenas com JSON:\n"
        '{"mapeamento": {"0": "categoria", "1": "categoria"}}'
    )

    try:
        client = genai.Client(api_key=resolved_key)
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        raw = getattr(response, "text", "") or ""
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            mapping = data.get("mapeamento", {})
            for i, seg in enumerate(segments):
                candidate = mapping.get(str(i))
                if candidate and candidate in (*MAPPABLE_SECTIONS, "ignorar"):
                    seg["sugerido"] = candidate
    except Exception:
        pass

    return segments


# ── Metadados do documento (título e autores) ───────────────────────────────────

_INSTITUTION_HINTS = (
    "universidade", "faculdade", "instituto", "centro universitario", "fundacao",
    "escola", "departamento", "curso", "graduacao", "bacharelado", "licenciatura",
    "tecnologo", "campus", "ministerio", "secretaria", "colegiado",
    "programa de pos", "centro de", "pontificia",
)
_ROLE_HINTS = (
    "orientador", "orientadora", "coorientador", "coorientadora", "professor",
    "professora", "prof.", "prof ", "dr.", "dra.", "msc", "m.sc", "ph.d", "phd",
    "banca", "examinador", "examinadora", "mestre", "doutor", "doutora",
)
_META_NOISE = (
    "resumo", "abstract", "resumen", "palavras-chave", "palavras chave",
    "keywords", "sumario", "trabalho de conclusao", "monografia", "dissertacao",
    "tese de", "como requisito", "requisito parcial", "obtencao do",
    "titulo de", "grau de", "submetido", "apresentad",
)


def _document_preamble(text: str) -> list[str]:
    """Return the non-empty lines that appear before the Introduction heading."""
    preamble: list[str] = []
    for raw_line in text.splitlines():
        line = re.sub(r"^#+\s*", "", raw_line).strip()
        if not line:
            continue
        if len(line) < 60 and _section_from_heading(line) == "introducao":
            break
        preamble.append(line)
        if len(preamble) >= 45 or sum(len(item) for item in preamble) > 2200:
            break
    return preamble


def _classify_preamble_line(line: str) -> str:
    norm = _strip_accents(line.lower())
    if any(hint in norm for hint in _INSTITUTION_HINTS):
        return "inst"
    if any(hint in norm for hint in _ROLE_HINTS):
        return "role"
    if any(hint in norm for hint in _META_NOISE):
        return "noise"
    letters = sum(c.isalpha() for c in line)
    digits = sum(c.isdigit() for c in line)
    if letters == 0 or digits > letters:
        return "noise"
    return "text"


# Marca de afiliação no fim de um nome: 1 ou 2 dígitos, sobrescritos ou símbolos ("Nome 1", "Nome¹", "Nome*").
# Números de 3 ou mais dígitos (um ano, por exemplo) não são removidos, e a linha deixa de parecer um nome.
_AFFILIATION_MARK = re.compile(r"(?:\s*(?<!\d)\d{1,2}(?!\d)|\s*[¹²³⁴⁵⁶⁷⁸⁹⁰*†‡])+\s*$")


def _author_fragments(line: str) -> list[str]:
    """Divide uma linha em possíveis nomes e tira de cada um a marca de afiliação."""
    fragments = (_AFFILIATION_MARK.sub("", f).strip() for f in re.split(r"[;,/]|\s+e\s+", line))
    return [f for f in fragments if f]


def _looks_like_person_name(fragment: str) -> bool:
    fragment = _AFFILIATION_MARK.sub("", fragment.strip()).strip()
    if not fragment or any(c.isdigit() for c in fragment):
        return False
    tokens = fragment.split()
    if not (2 <= len(tokens) <= 6) or len(fragment) > 60:
        return False
    capitalized = sum(1 for tok in tokens if tok[:1].isupper())
    return capitalized >= len(tokens) - 1


def _metadata_heuristic(text: str) -> dict[str, Any]:
    preamble = _document_preamble(text)

    # Agrupa linhas "de texto" consecutivas em blocos candidatos a título.
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in preamble:
        if _classify_preamble_line(line) == "text":
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)

    authors: list[str] = []

    def _collect_authors(line: str) -> None:
        for fragment in _author_fragments(line):
            if _looks_like_person_name(fragment) and fragment not in authors:
                authors.append(fragment)

    def _is_author_line(line: str) -> bool:
        fragments = _author_fragments(line)
        return bool(fragments) and all(_looks_like_person_name(f) for f in fragments)

    title = ""
    title_block: list[str] = []
    if blocks:
        # O bloco de título tende a ser o de maior extensão textual.
        title_block = max(blocks, key=lambda b: sum(len(item) for item in b))
        # Dentro do bloco, separa linhas com cara de nome (autores) das de título.
        title_lines: list[str] = []
        for line in title_block:
            if _is_author_line(line):
                _collect_authors(line)
            else:
                title_lines.append(line)
        title = _normalize_spaces(" ".join(title_lines))

    # Autores adicionais em linhas de texto fora do bloco de título.
    for line in preamble:
        if line in title_block or _classify_preamble_line(line) != "text":
            continue
        _collect_authors(line)

    return {"titulo": title, "autores": authors[:8], "extraido_por": "regras"}


def extract_document_metadata(text: str, api_key: str | None = None) -> dict[str, Any]:
    """Extrai título e autores do preâmbulo: heurística local, refinada por IA quando há chave."""
    heuristic = _metadata_heuristic(text)

    resolved_key = api_key  # a rota decide o uso da IA; sem chave explícita, só regras locais
    if not resolved_key:
        return heuristic

    preamble_text = "\n".join(_document_preamble(text))[:2200]
    if not preamble_text.strip():
        return heuristic

    prompt = (
        "Extraia os metadados acadêmicos do trecho inicial de um documento (TCC ou artigo científico).\n"
        "Identifique o título completo do trabalho e os nomes dos autores. "
        "NÃO inclua orientadores, coorientadores, membros de banca, instituições, "
        "cursos, datas ou cidades na lista de autores.\n\n"
        "Responda apenas com JSON no formato:\n"
        '{"titulo": "...", "autores": ["..."]}\n\n'
        f"Trecho inicial:\n{preamble_text}"
    )

    try:
        client = genai.Client(api_key=resolved_key)
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        raw = getattr(response, "text", "") or ""
        json_match = re.search(r"\{.*\}", raw, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            titulo = _normalize_spaces(str(data.get("titulo", ""))) or heuristic["titulo"]
            autores_raw = data.get("autores", [])
            autores = [
                _normalize_spaces(str(a)) for a in autores_raw
                if isinstance(a, str) and a.strip()
            ]
            return {
                "titulo": titulo,
                "autores": autores or heuristic["autores"],
                "extraido_por": "ia",
            }
    except Exception:
        pass

    return heuristic


# ── Elementos da Introdução ─────────────────────────────────────────────────────

INTRO_ELEMENT_LABELS = {
    "contextualizacao": "Contextualização do tema",
    "problema": "Problema / questão de pesquisa",
    "lacuna": "Lacuna identificada",
    "justificativa": "Justificativa / relevância",
    "objetivo_geral": "Objetivo geral",
    "objetivos_especificos": "Objetivos específicos",
    "proposta": "Proposta do trabalho",
    "contribuicao": "Contribuição esperada",
    "metodologia": "Indicação de metodologia",
}

# Cada regra: (tipo, pistas fortes, pistas fracas). Pistas comparadas sem acento.
_INTRO_ELEMENT_RULES: list[tuple[str, tuple[str, ...], tuple[str, ...]]] = [
    ("objetivo_geral",
     ("objetivo geral", "tem como objetivo", "tem por objetivo", "este trabalho objetiva",
      "o objetivo deste", "objetivo deste estudo", "objetivo desta pesquisa", "tem o objetivo de"),
     ("objetivo", "visa ", "pretende", "busca ", "propoe-se a")),
    ("objetivos_especificos",
     ("objetivos especificos",),
     ("especificamente", "dentre os objetivos")),
    ("problema",
     ("problema de pesquisa", "questao de pesquisa", "questao norteadora",
      "pergunta de pesquisa", "problematica", "questao central"),
     ("o problema", "de que forma", "como garantir", "como pode", "como resolver")),
    ("lacuna",
     ("lacuna",),
     ("ainda nao", "pouco explorado", "carencia", "escassez", "falta de",
      "nao ha consenso", "poucos estudos", "pouca atencao")),
    ("justificativa",
     ("justifica-se", "se justifica", "justificativa"),
     ("relevancia", "importancia", "torna-se relevante", "necessidade de", "motiva")),
    ("proposta",
     ("este trabalho propoe", "propoe-se", "propomos", "apresenta-se uma proposta",
      "este artigo propoe"),
     ("proposta", "este trabalho apresenta", "desenvolve-se")),
    ("contribuicao",
     ("contribuicao deste", "as contribuicoes deste"),
     ("contribuir", "espera-se que", "beneficio", "impacto esperado")),
    ("metodologia",
     ("abordagem metodologica", "metodologia adotada"),
     ("metodologia", "por meio de", "utilizou-se", "foi realizada", "aplicou-se")),
    ("contextualizacao",
     (),
     ("atualmente", "nos ultimos anos", "cada vez mais", "cenario", "panorama", "contexto")),
]


def _intro_paragraphs(intro_text: str) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", intro_text) if p.strip()]
    if len(paras) <= 1:
        sentences = _split_sentences(intro_text)
        if len(sentences) > 1:
            return sentences
    return paras or [intro_text.strip()]


def _intro_elements_heuristic(intro_text: str) -> list[dict[str, Any]]:
    paragraphs = _intro_paragraphs(intro_text)
    total = len(paragraphs)
    found: list[dict[str, Any]] = []
    per_type_count: dict[str, int] = {}

    for p_idx, paragraph in enumerate(paragraphs):
        sentences = _split_sentences(paragraph) or [paragraph]
        norm_para = _strip_accents(paragraph.lower())
        for tipo, strong, weak in _INTRO_ELEMENT_RULES:
            if per_type_count.get(tipo, 0) >= 2:
                continue
            hit_strong = any(cue in norm_para for cue in strong)
            hit_weak = hit_strong or any(cue in norm_para for cue in weak)
            if not hit_weak:
                continue
            # Escolhe a frase do parágrafo que contém a pista.
            cues = strong if hit_strong else weak
            excerpt = paragraph
            for sentence in sentences:
                norm_sentence = _strip_accents(sentence.lower())
                if any(cue in norm_sentence for cue in cues):
                    excerpt = sentence
                    break
            excerpt = _normalize_spaces(excerpt)[:600]
            if any(e["trecho"] == excerpt and e["tipo"] == tipo for e in found):
                continue
            ratio = p_idx / max(total - 1, 1)
            posicao = "início" if ratio < 0.34 else "meio" if ratio < 0.67 else "final"
            confianca = "media" if hit_strong else "baixa"
            found.append({
                "tipo": tipo,
                "rotulo": INTRO_ELEMENT_LABELS[tipo],
                "trecho": excerpt,
                "localizacao": f"Parágrafo {p_idx + 1} ({posicao} da introdução)",
                "confianca": confianca,
                "usar": confianca != "baixa",
            })
            per_type_count[tipo] = per_type_count.get(tipo, 0) + 1

    return found[:14]


def _intro_elements_ai(intro_text: str, api_key: str) -> list[dict[str, Any]]:
    """Identifica elementos da Introdução via Gemini; lança exceção em falha de API/parse."""
    tipos = ", ".join(INTRO_ELEMENT_LABELS.keys())
    prompt = (
        "Analise o texto da Introdução de um trabalho acadêmico (TCC ou artigo).\n"
        "Localize trechos que representem os seguintes tipos de elemento: "
        f"{tipos}.\n"
        "Regras importantes:\n"
        "- Use SEMPRE o texto original do documento no campo 'trecho', sem reescrever ou parafrasear.\n"
        "- Um mesmo trecho pode conter mais de um elemento; nesse caso, gere um item para cada elemento.\n"
        "- Indique a localização aproximada (ex.: 'início da introdução', 'parágrafo 2').\n"
        "- Indique o grau de confiança como 'alta', 'media' ou 'baixa'.\n\n"
        "Responda apenas com JSON:\n"
        '{"elementos": [{"tipo": "...", "trecho": "...", "localizacao": "...", "confianca": "alta|media|baixa"}]}\n\n'
        f"Introdução:\n{intro_text[:4000]}"
    )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    raw = getattr(response, "text", "") or ""
    json_match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not json_match:
        raise ValueError("Resposta da IA sem JSON reconhecível.")

    data = json.loads(json_match.group())
    elementos: list[dict[str, Any]] = []
    for item in data.get("elementos", []):
        tipo = str(item.get("tipo", "")).strip().lower()
        trecho = _normalize_spaces(str(item.get("trecho", "")))
        if tipo not in INTRO_ELEMENT_LABELS or not trecho:
            continue
        confianca = str(item.get("confianca", "media")).strip().lower()
        if confianca not in {"alta", "media", "baixa"}:
            confianca = "media"
        elementos.append({
            "tipo": tipo,
            "rotulo": INTRO_ELEMENT_LABELS[tipo],
            "trecho": trecho[:600],
            "localizacao": _normalize_spaces(str(item.get("localizacao", ""))) or "Introdução",
            "confianca": confianca,
            "usar": confianca != "baixa",
        })
    return elementos


def analyze_intro_elements(intro_text: str, api_key: str | None = None) -> list[dict[str, Any]]:
    """Identifica elementos acadêmicos na Introdução: regras locais, refinadas por IA com fallback."""
    intro_text = (intro_text or "").strip()
    if not intro_text:
        return []

    heuristic = _intro_elements_heuristic(intro_text)

    resolved_key = api_key  # a rota decide o uso da IA; sem chave explícita, só regras locais
    if not resolved_key:
        return heuristic

    try:
        elementos = _intro_elements_ai(intro_text, resolved_key)
        return elementos or heuristic
    except Exception:
        return heuristic


# ── Montagem das seções a partir do mapeamento confirmado ───────────────────────

# Quais elementos da Introdução podem suprir cada seção central ausente.
_INTRO_ELEMENT_TO_SECTION = {
    "problema": ("problema", "lacuna"),
    "objetivos": ("objetivo_geral", "objetivos_especificos", "proposta"),
}


def apply_intro_elements(
    sections: dict[str, str],
    intro_elements: list[dict] | None = None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Resolve a origem de Problema/Objetivos: seção própria > trechos confirmados da Introdução > ausente."""
    confirmed = [e for e in (intro_elements or []) if e.get("usar")]
    origem: dict[str, str] = {}

    for section_key, tipos in _INTRO_ELEMENT_TO_SECTION.items():
        if sections.get(section_key):
            origem[section_key] = "secao_propria"
            continue
        trechos = [
            e["trecho"] for e in confirmed
            if e.get("tipo") in tipos and e.get("trecho")
        ]
        if trechos:
            sections[section_key] = _normalize_spaces("\n".join(trechos))
            origem[section_key] = "introducao"
        else:
            origem[section_key] = "ausente"

    return sections, origem


def assemble_sections_from_mapping(
    segments: list[dict],
    user_mapping: dict[str, str],
    intro_elements: list[dict] | None = None,
) -> dict[str, Any]:
    """Monta as seções, o referencial (contexto) e a origem a partir do mapeamento confirmado pelo usuário."""
    buckets: dict[str, list[str]] = {key: [] for key in MAPPABLE_SECTIONS}
    for idx, seg in enumerate(segments):
        role = user_mapping.get(str(idx)) or seg.get("sugerido")
        if role not in MAPPABLE_SECTIONS:
            continue
        text = (seg.get("content") or "").strip()
        if text:
            buckets[role].append(text)

    sections = {
        key: _normalize_spaces("\n".join(buckets[key])) for key in SECTIONS_ORDER
    }
    referencial = _normalize_spaces("\n".join(buckets["referencial"]))
    sections, origem = apply_intro_elements(sections, intro_elements)

    return {
        "sections": sections,
        "referencial": referencial,
        "origem_secoes": origem,
    }