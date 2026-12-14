"""Captura dos trechos críticos: TCC B analisado com a Conclusão do TCC A, sem IA, rigor Médio.

Uso: python experimentos/scripts/capturar_troca.py (depois de trocar_conclusao.py)

1. Monta os segmentos do TCC B com o conteúdo do segmento mapeado como Conclusão trocado pelo do TCC A,
   chama /api/analyze-mapped e confere seções, IGC, classificação, similaridades e pares com trecho
   crítico contra trocar_conclusao.py e resultados/troca_conclusao.csv. Para em qualquer divergência.
2. Grava a resposta em privado/capturas_troca/ (tem texto dos TCCs).

Uso das telas: python experimentos/scripts/capturar_troca.py capturar
   Com o servidor (uvicorn main:app --port 8765) e um Firefox sem janela escutando o WebDriver BiDi
   (firefox --headless --remote-debugging-port 9333) já abertos. Preenche a própria interface
   (static/app.js) com a resposta gravada, recorta o painel de resultados e os alertas críticos e grava,
   em privado/capturas_troca/, as imagens sem cobertura e as áreas com texto dos TCCs (*.areas.json).

Uso da cobertura: python experimentos/scripts/capturar_troca.py cobrir
   Cobre as áreas com retângulos sólidos, na cor das capturas anteriores, e grava em resultados/capturas/.
"""
import asyncio
import base64
import csv
import io
import json
import sys

from PIL import Image, ImageDraw

from comum import PRIVADO, RESULTADOS, cliente, ler_json, salvar_json
from trocar_conclusao import analisar, montar, sim

X, Y = "B", "A"
SAIDA = PRIVADO / "capturas_troca"


def unico_segmento_de_conclusao(mapa: dict) -> int:
    indices = [int(i) for i, papel in mapa["user_mapping"].items() if papel == "conclusao"]
    assert len(indices) == 1, indices
    return indices[0]


def resposta_da_rota() -> dict:
    extracao_x = ler_json(PRIVADO / "extracao" / f"TCC_{X}.json")
    mapa_x = ler_json(PRIVADO / "mapeamentos" / f"TCC_{X}.json")
    extracao_y = ler_json(PRIVADO / "extracao" / f"TCC_{Y}.json")
    mapa_y = ler_json(PRIVADO / "mapeamentos" / f"TCC_{Y}.json")
    assert mapa_x["confirmado"] and mapa_y["confirmado"]

    segmentos = [dict(s) for s in extracao_x["segments"]]
    conclusao_y = extracao_y["segments"][unico_segmento_de_conclusao(mapa_y)]["content"]
    segmentos[unico_segmento_de_conclusao(mapa_x)]["content"] = conclusao_y

    resposta = cliente.post("/api/analyze-mapped", json={
        "segments": segmentos,
        "user_mapping": mapa_x["user_mapping"],
        "intro_elementos": mapa_x["intro_elementos"],
        "metadados": extracao_x["metadados"],  # só para a tela; é coberto na imagem final
        "rigor": "Médio",
        "use_gemini": False,
    })
    resposta.raise_for_status()
    resultado = resposta.json()
    assert "gemini_report" not in resultado and "gemini_erro" not in resultado
    return resultado


def conferir(resultado: dict) -> None:
    montagem = montar(X)
    secoes = dict(montagem["sections"], conclusao=montar(Y)["sections"]["conclusao"])
    assert resultado["secoes_extraidas"] == secoes, "seções da rota diferentes das de trocar_conclusao.py"

    direto = analisar(montagem, secoes)
    assert resultado["matriz_similaridade"] == direto["matriz_similaridade"], "similaridades divergem"
    assert resultado["painel_geral"] == direto["painel_geral"], "painel divergente"
    assert resultado["trechos_criticos"] == direto["trechos_criticos"], "trechos críticos divergem"

    with open(RESULTADOS / "troca_conclusao.csv", encoding="utf-8") as f:
        linha = next(r for r in csv.DictReader(f) if r["x"] == f"TCC {X}" and r["conclusao_de"] == f"TCC {Y}")
    painel = resultado["painel_geral"]
    assert painel["igc"] == float(linha["igc_troca"]), (painel["igc"], linha["igc_troca"])
    assert painel["classificacao"] == linha["classificacao_troca"]
    assert sim(resultado, "Problema ↔ Conclusão") == float(linha["prob_conc_depois"])
    assert sim(resultado, "Resultados ↔ Conclusão") == float(linha["res_conc_depois"])
    assert len(resultado["trechos_criticos"]) == int(linha["trechos_criticos_depois"])
    assert "; ".join(t["par"] for t in resultado["trechos_criticos"]) == linha["pares_com_trecho_critico"]

    print(f"IGC {painel['igc']} ({painel['classificacao']}), {painel['pares_avaliados']} pares no IGC")
    for r in resultado["matriz_similaridade"]:
        print(f"  {r['par']}: {r['similaridade']} ({r['faixa']}){' fora do IGC' if r['fora_do_igc'] else ''}")
    for t in resultado["trechos_criticos"]:
        print(f"  trecho crítico em {t['par']}: par {t['score_par']}, trecho {t['score_trecho']}")


# Áreas com texto dos TCCs, em pixels da página: título e autores, o texto citado de cada trecho
# (sem o rótulo "Trecho A:"/"Trecho B:") e os termos que a sugestão insere entre as partes fixas da frase.
LIMITES_JS = """(() => {
  const caixa = b => [b.left + scrollX, b.top + scrollY, b.right + scrollX, b.bottom + scrollY];
  const linhas = range => [...range.getClientRects()].map(caixa);
  const depoisDoRotulo = el => { const r = document.createRange(); r.setStartAfter(el.querySelector('strong')); r.setEnd(el, el.childNodes.length); return linhas(r); };
  const termos = el => {
    const no = el.firstChild, t = no.textContent, ini = t.indexOf('cobre com clareza ') + 'cobre com clareza '.length, fim = t.indexOf('. Sugestão:');
    const r = document.createRange(); r.setStart(no, ini); r.setEnd(no, fim); return linhas(r);
  };
  const titulo = [...document.querySelectorAll('.section-heading')].find(e => e.textContent.trim() === 'Alertas Críticos');
  const cartoes = [...document.querySelectorAll('.alert-card')];
  return JSON.stringify({
    largura: document.documentElement.scrollWidth,
    matriz: caixa(document.querySelector('.sim-table').closest('.card').getBoundingClientRect()),
    alertas: [...caixa(titulo.getBoundingClientRect()).slice(0, 2), ...caixa(cartoes.at(-1).getBoundingClientRect()).slice(2)],
    cabecalho: [...document.querySelectorAll('.results-meta')].map(e => caixa(e.getBoundingClientRect())),
    trechos: [...document.querySelectorAll('.alert-excerpt')].flatMap(depoisDoRotulo),
    termos_sugestao: [...document.querySelectorAll('.alert-suggestion')].flatMap(termos),
  });
})()"""
MARGEM = 16


async def pagina(resultado: dict) -> tuple[Image.Image, dict]:
    import websockets
    async with websockets.connect("ws://127.0.0.1:9333/session", max_size=None) as ws:
        n = 0

        async def cmd(metodo, params):
            nonlocal n
            n += 1
            await ws.send(json.dumps({"id": n, "method": metodo, "params": params}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == n:
                    if "error" in r:
                        raise RuntimeError(r)
                    return r["result"]

        async def avaliar(expressao):
            r = await cmd("script.evaluate", {"expression": expressao, "target": {"context": ctx}, "awaitPromise": False})
            return r["result"].get("value")

        await cmd("session.new", {"capabilities": {}})
        ctx = (await cmd("browsingContext.getTree", {}))["contexts"][0]["context"]
        await cmd("browsingContext.setViewport", {"context": ctx, "viewport": {"width": 1280, "height": 900}})
        await cmd("browsingContext.navigate", {"context": ctx, "url": "http://localhost:8765/", "wait": "complete"})
        await asyncio.sleep(2)  # a página só desenha depois de /api/check-ai
        await avaliar("state.useAI = false; state.rigor = 'Médio'; state.phase = 'upload'; state.uploadStep = 5; "
                      f"state.results = {json.dumps(resultado, ensure_ascii=False)}; render(); window.scrollTo(0, 0); 1")
        await asyncio.sleep(2)  # animação da barra do IGC
        limites = json.loads(await avaliar(LIMITES_JS))
        img = await cmd("browsingContext.captureScreenshot", {"context": ctx, "origin": "document"})
        await cmd("session.end", {})
    return Image.open(io.BytesIO(base64.b64decode(img["data"]))).convert("RGB"), limites


def recortar(img: Image.Image, caixa, areas, nome: str) -> None:
    x0, y0, x1, y1 = (round(v) for v in caixa)
    img.crop((x0, y0, x1, y1)).save(SAIDA / f"{nome}.png")
    relativas = {k: [[a[0] - x0, a[1] - y0, a[2] - x0, a[3] - y0] for a in v] for k, v in areas.items()}
    salvar_json(SAIDA / f"{nome}.areas.json", relativas)
    print(f"{nome}.png: {x1 - x0}x{y1 - y0}, áreas: { {k: len(v) for k, v in relativas.items()} }")


def capturar() -> None:
    resultado = ler_json(SAIDA / "resposta_B_com_conclusao_A.json")
    img, lim = asyncio.run(pagina(resultado))
    assert len(lim["trechos"]) >= 4 and len(lim["termos_sugestao"]) >= 2, lim
    recortar(img, (0, 0, lim["largura"], lim["matriz"][3] + MARGEM),
             {"cabecalho": lim["cabecalho"]}, "resultado_TCC_B_conclusao_A")
    a = lim["alertas"]
    recortar(img, (a[0] - MARGEM, a[1] - MARGEM, a[2] + MARGEM, a[3] + MARGEM),
             {"trechos": lim["trechos"], "termos_sugestao": lim["termos_sugestao"]}, "trechos_criticos_TCC_B_conclusao_A")


COR_COBERTURA = (71, 85, 105)
IMAGENS = ["resultado_TCC_B_conclusao_A", "trechos_criticos_TCC_B_conclusao_A"]


def cobrir() -> None:
    for nome in IMAGENS:
        img = Image.open(SAIDA / f"{nome}.png").convert("RGB")
        desenho = ImageDraw.Draw(img)
        areas = [a for v in ler_json(SAIDA / f"{nome}.areas.json").values() for a in v]
        for x0, y0, x1, y1 in areas:
            desenho.rectangle((x0, y0 - 3, x1, y1 + 3), fill=COR_COBERTURA)  # 3 px: pontas de "|" passam da linha
        img.save(RESULTADOS / "capturas" / f"{nome}.png")
        print(f"{nome}.png: {len(areas)} áreas cobertas")


if __name__ == "__main__" and sys.argv[1:] == ["capturar"]:
    capturar()
elif __name__ == "__main__" and sys.argv[1:] == ["cobrir"]:
    cobrir()
elif __name__ == "__main__":
    resultado = resposta_da_rota()
    conferir(resultado)
    salvar_json(SAIDA / "resposta_B_com_conclusao_A.json", resultado)
    print("Tudo confere com trocar_conclusao.py e troca_conclusao.csv.")
