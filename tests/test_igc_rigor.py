"""Item d: a classificação e a cor do IGC seguem os limiares do nível de rigor escolhido."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

import coerencia_engine as engine

APP_JS = Path(__file__).parent.parent / "static" / "app.js"
VERDE, AMARELO, VERMELHO = "#4ade80", "#facc15", "#f87171"

# (rigor, IGC, classificação esperada, cor esperada), nos limites exatos de cada faixa
CASOS = []
for rigor, lim in engine.RIGOR_THRESHOLDS.items():
    CASOS += [
        (rigor, lim["forte"], "Boa coerência estrutural", VERDE),
        (rigor, round(lim["forte"] - 0.0001, 4), "Coerência moderada", AMARELO),
        (rigor, lim["moderada"], "Coerência moderada", AMARELO),
        (rigor, round(lim["moderada"] - 0.0001, 4), "Incoerência significativa", VERMELHO),
    ]


def analisar(monkeypatch, score, rigor):
    """Analisa só o par Introdução ↔ Objetivos; com um par, o IGC é a própria similaridade."""
    vetores = np.array([[score, np.sqrt(1 - score**2)]] * len(engine.SECTIONS_ORDER))
    vetores[engine.SECTIONS_ORDER.index("introducao")] = [1.0, 0.0]
    monkeypatch.setattr(engine, "_load_model", lambda _: None)
    monkeypatch.setattr(engine, "_to_embeddings", lambda *_: vetores)
    monkeypatch.setattr(engine, "_critical_excerpt", lambda *_: ("trecho a", "trecho b", 0.1))
    config = engine.AnalysisConfig("Análise detalhada", "Sentence-BERT padrão", rigor)
    return engine.analyze_sections({"introducao": "texto a", "objetivos": "texto b"}, config)


@pytest.mark.parametrize("rigor, igc, classificacao, _cor", CASOS)
def test_classificacao_do_igc_segue_o_rigor(monkeypatch, rigor, igc, classificacao, _cor):
    painel = analisar(monkeypatch, igc, rigor)["painel_geral"]
    assert painel["igc"] == pytest.approx(igc)
    assert painel["classificacao"] == classificacao
    lim = engine.RIGOR_THRESHOLDS[rigor]
    assert painel["limiares"] == {"forte": lim["forte"], "moderada": lim["moderada"]}


def test_mesmo_igc_muda_de_faixa_com_o_rigor(monkeypatch):
    """0,70 era sempre 'boa' nas faixas fixas; no rigor alto fica abaixo do limite forte (0,74)."""
    classificar = lambda rigor: analisar(monkeypatch, 0.70, rigor)["painel_geral"]["classificacao"]
    assert classificar("Médio") == "Boa coerência estrutural"
    assert classificar("Alto") == "Coerência moderada"


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js não instalado")
@pytest.mark.parametrize("rigor, igc, _classificacao, cor", CASOS)
def test_cor_do_painel_usa_os_limiares_do_backend(monkeypatch, rigor, igc, _classificacao, cor):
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
    resultado = analisar(monkeypatch, igc, rigor)
    saida = subprocess.run(
        ["node", "-e", script, str(APP_JS)],
        input=json.dumps(resultado), capture_output=True, text=True,
    )
    assert saida.returncode == 0, saida.stderr
    assert f'class="igc-number" style="color:{cor}"' in saida.stdout
