"""Item b: a opção "Sim, usar IA" avisa que trechos do documento são enviados ao Google."""
from pathlib import Path

APP_JS = Path(__file__).parent.parent / "static" / "app.js"
AVISO = (
    "Ao ativar esta opção, trechos do documento, incluindo o título e o nome dos autores, "
    "são enviados ao Google pela API do Gemini. Se a chave de API for da cota gratuita, "
    "o Google pode usar esse conteúdo para aprimorar seus produtos. "
    "Para trabalhos inéditos ou confidenciais, use a opção apenas SBERT."
)


def test_aviso_fica_dentro_da_opcao_com_ia():
    codigo = APP_JS.read_text(encoding="utf-8")
    inicio = codigo.index('id="btn-use-ai"')
    fim = codigo.index('id="btn-no-ai"')
    opcao_ia = " ".join(codigo[inicio:fim].split())
    assert AVISO in opcao_ia
    assert 'class="partial-notice" id="aviso-gemini"' in opcao_ia
