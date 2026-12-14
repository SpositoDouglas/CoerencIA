"""Item e: quando os Objetivos vêm da Introdução, o par Introdução ↔ Objetivos aparece na matriz, mas fica fora do IGC."""
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

import coerencia_engine as engine
import main

APP_JS = Path(__file__).parent.parent / "static" / "app.js"
PAR = "Introdução ↔ Objetivos"

# Objetivos com o mesmo vetor da Introdução (similaridade 1,0, como acontece quando um é pedaço do outro).
# Os demais pares: Objetivos ↔ Metodologia 0,6; Objetivos ↔ Resultados 0,6; Problema ↔ Conclusão 1,0;
# Resultados ↔ Conclusão 1,0.
VETORES = {
    "introducao": [1.0, 0.0], "objetivos": [1.0, 0.0],
    "problema": [0.6, 0.8], "metodologia": [0.6, 0.8], "resultados": [0.6, 0.8], "conclusao": [0.6, 0.8],
}


def analisar(monkeypatch, origem, secoes=None):
    secoes = secoes or {k: f"Texto de {k}." for k in VETORES}
    vetores = np.array([VETORES[k] for k in engine.SECTIONS_ORDER])
    monkeypatch.setattr(engine, "_load_model", lambda _: None)
    monkeypatch.setattr(engine, "_to_embeddings", lambda *_: vetores)
    monkeypatch.setattr(engine, "_critical_excerpt", lambda *_: ("trecho a", "trecho b", 0.1))
    config = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", "Médio")
    completas = {k: secoes.get(k, "") for k in engine.SECTIONS_ORDER}
    return engine.analyze_sections(completas, config, origem_secoes=origem)


def linha(resultado, par=PAR):
    return next(r for r in resultado["matriz_similaridade"] if r["par"] == par)


def test_objetivos_de_secao_propria_entram_no_igc(monkeypatch):
    resultado = analisar(monkeypatch, {"problema": "secao_propria", "objetivos": "secao_propria"})
    painel = resultado["painel_geral"]
    assert linha(resultado)["fora_do_igc"] is False
    assert "aviso_igc" not in linha(resultado)
    assert painel["igc"] == pytest.approx((1.0 + 0.6 + 0.6 + 1.0 + 1.0) / 5)
    assert painel["pares_avaliados"] == 5
    assert painel["pares_fora_do_igc"] == 0


def test_objetivos_da_introducao_ficam_visiveis_mas_fora_do_igc(monkeypatch):
    resultado = analisar(monkeypatch, {"problema": "secao_propria", "objetivos": "introducao"})
    painel = resultado["painel_geral"]
    par = linha(resultado)
    assert par["fora_do_igc"] is True
    assert par["similaridade"] == pytest.approx(1.0)
    assert "pedaço dela mesma" in par["aviso_igc"]
    # Os outros pares continuam no IGC, inclusive os que usam os Objetivos com outra seção.
    assert all(not r["fora_do_igc"] for r in resultado["matriz_similaridade"] if r["par"] != PAR)
    assert painel["igc"] == pytest.approx((0.6 + 0.6 + 1.0 + 1.0) / 4)
    assert painel["pares_avaliados"] == 4
    assert painel["pares_fora_do_igc"] == 1
    assert len(resultado["matriz_similaridade"]) == 5


def test_problema_da_introducao_nao_afeta_os_pares(monkeypatch):
    """O Problema só participa de Problema ↔ Conclusão, que não compara com a Introdução."""
    resultado = analisar(monkeypatch, {"problema": "introducao", "objetivos": "secao_propria"})
    assert not any(r["fora_do_igc"] for r in resultado["matriz_similaridade"])
    assert resultado["painel_geral"]["pares_avaliados"] == 5


def test_par_fora_do_igc_sozinho_deixa_o_igc_nulo(monkeypatch):
    secoes = {"introducao": "Texto da introdução.", "objetivos": "Objetivo extraído."}
    resultado = analisar(monkeypatch, {"objetivos": "introducao"}, secoes)
    painel = resultado["painel_geral"]
    assert painel["igc"] is None
    assert painel["classificacao"] == "Avaliação impossível: nenhum par pode entrar no IGC"
    assert painel["pares_avaliados"] == 0
    assert painel["pares_fora_do_igc"] == 1
    assert painel["pares_ignorados"] == 4
    assert linha(resultado)["fora_do_igc"] is True

    client = MagicMock()
    monkeypatch.setattr(engine.genai, "Client", client)
    main._attach_gemini_report(resultado, secoes, "Médio", "chave")
    client.assert_not_called()
    assert resultado["gemini_erro"] == "Nenhum par pôde entrar no IGC; não há resultado para interpretar."


def test_prompt_do_gemini_informa_par_fora_do_igc(monkeypatch):
    resultado = analisar(monkeypatch, {"problema": "secao_propria", "objetivos": "introducao"})
    client = MagicMock()
    client.return_value.models.generate_content.return_value = SimpleNamespace(text="diagnóstico")
    monkeypatch.setattr(engine.genai, "Client", client)
    main._attach_gemini_report(resultado, resultado["secoes_extraidas"], "Médio", "chave")
    prompt = client.return_value.models.generate_content.call_args.kwargs["contents"]
    assert f"- {PAR}: 1.00 (Forte alinhamento). FORA DO IGC: {linha(resultado)['aviso_igc']}" in prompt
    assert "(4 de 5 pares avaliados)" in prompt


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js não instalado")
def test_interface_mostra_o_aviso_na_linha_do_par(monkeypatch):
    resultado = analisar(monkeypatch, {"problema": "secao_propria", "objetivos": "introducao"})
    script = """
    const dados = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    globalThis.document = { getElementById: () => null, querySelectorAll: () => [], addEventListener() {} };
    globalThis.requestAnimationFrame = f => f();
    globalThis.fetch = async () => ({ ok: false });
    const codigo = require('fs').readFileSync(process.argv[1], 'utf8');
    require('vm').runInThisContext(codigo + `
      globalThis.montar = r => { state.results = r; return renderResultsPage(); };`);
    console.log(montar(dados));
    process.exit(0);
    """
    saida = subprocess.run(
        ["node", "-e", script, str(APP_JS)],
        input=json.dumps(resultado), capture_output=True, text=True,
    )
    assert saida.returncode == 0, saida.stderr
    html = saida.stdout
    assert f'{PAR} <span class="insuf-tag">fora do IGC</span>' in html
    assert linha(resultado)["aviso_igc"] in html
    assert "4 de 5 pares estratégicos entram no IGC." in html
    assert "Pares marcados como fora do IGC" in html
    assert "seção ausente" not in html
