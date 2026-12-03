"""Correção 2: documento sem nenhum par avaliável não recebe nota."""
import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

import coerencia_engine as engine
import main

CLASSIFICACAO = "Avaliação impossível: nenhum par possui as duas seções"
APP_JS = Path(__file__).parent.parent / "static" / "app.js"


def analisar(monkeypatch, **secoes):
    monkeypatch.setattr(engine, "_load_model", lambda _: None)
    monkeypatch.setattr(engine, "_to_embeddings", lambda _, textos: np.zeros((len(textos), 2)))
    config = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", "Médio")
    return engine.analyze_sections({key: secoes.get(key, "") for key in engine.SECTIONS_ORDER}, config)


@pytest.fixture
def resultado(monkeypatch):
    return analisar(monkeypatch)


@pytest.mark.parametrize("secoes", [{}, {"metodologia": "Texto da metodologia."}], ids=["todas-vazias", "uma-secao"])
def test_sem_par_avaliavel_nao_gera_igc(monkeypatch, secoes):
    resultado = analisar(monkeypatch, **secoes)
    painel = resultado["painel_geral"]
    assert painel["igc"] is None
    assert painel["classificacao"] == CLASSIFICACAO
    assert painel["pares_avaliados"] == 0
    assert len(resultado["pares_nao_avaliados"]) == 5


def test_gemini_nao_e_chamado_sem_pares(resultado, monkeypatch):
    client = MagicMock()
    monkeypatch.setattr(engine.genai, "Client", client)
    main._attach_gemini_report(resultado, resultado["secoes_extraidas"], "Médio", "chave")
    client.assert_not_called()
    assert "gemini_report" not in resultado
    assert resultado["gemini_erro"] == "Nenhum par de seções pôde ser avaliado; não há resultado para interpretar."


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js não instalado")
def test_interface_mostra_igc_nulo_sem_nota(resultado):
    script = """
    const dados = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    const fill = { style: { width: '0%' } };
    globalThis.document = {
      getElementById: id => id === 'igc-fill' ? fill : null,
      querySelectorAll: () => [], addEventListener() {},
    };
    globalThis.requestAnimationFrame = f => f();
    globalThis.fetch = async () => ({ ok: false });
    const codigo = require('fs').readFileSync(process.argv[1], 'utf8');
    require('vm').runInThisContext(codigo + `
      globalThis.montar = r => { state.results = r; const h = renderResultsPage(); attachHandlers(); return h; };`);
    const html = montar(dados);
    console.log(JSON.stringify({ html, largura: fill.style.width }));
    process.exit(0);
    """
    saida = subprocess.run(
        ["node", "-e", script, str(APP_JS)],
        input=json.dumps(resultado), capture_output=True, text=True,
    )
    assert saida.returncode == 0, saida.stderr
    tela = json.loads(saida.stdout)
    assert 'style="color:#9ca3af">—</div>' in tela["html"]
    assert "#f87171" not in tela["html"]
    assert tela["largura"] == "0%"
