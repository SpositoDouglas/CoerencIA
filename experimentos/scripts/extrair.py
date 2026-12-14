"""Etapa 2, parte 1: extrai os segmentos de cada TCC pela rota /api/extract-segments, sem IA.

Uso: python experimentos/scripts/extrair.py
Grava a resposta da rota em privado/extracao/TCC_X.json (contém texto do TCC) e cria
privado/mapeamentos/TCC_X.json com a sugestão, para o usuário confirmar ou corrigir.
Um mapeamento já existente não é sobrescrito.
"""
from comum import PRIVADO, cliente, salvar_json, tccs

for tcc in tccs():
    codigo = tcc["codigo"]
    pdf = PRIVADO / "tccs" / tcc["arquivo"]
    resposta = cliente.post(
        "/api/extract-segments",
        files={"file": (pdf.name, pdf.read_bytes(), "application/pdf")},
        data={"propose_mapping": "false"},
    )
    resposta.raise_for_status()
    extracao = resposta.json()
    salvar_json(PRIVADO / "extracao" / f"TCC_{codigo}.json", extracao)

    destino = PRIVADO / "mapeamentos" / f"TCC_{codigo}.json"
    if not destino.exists():
        salvar_json(destino, {
            "codigo": codigo,
            "confirmado": False,
            "user_mapping": {str(i): s.get("sugerido") or "ignorar" for i, s in enumerate(extracao["segments"])},
            "intro_elementos": extracao["intro_elementos"],
        })

    print(f"\n=== TCC {codigo}: {len(extracao['segments'])} segmentos")
    for i, s in enumerate(extracao["segments"]):
        inicio = " ".join((s.get("content") or "").split())[:80]
        print(f"  {i:>2} | {(s.get('heading') or '(sem título)')[:40]:40} | {s.get('sugerido') or '-':11} | {inicio}")
    print("  Elementos da Introdução:")
    for i, e in enumerate(extracao["intro_elementos"]):
        print(f"  {i:>2} | {e['tipo']:22} | {e['confianca']:5} | usar={e['usar']!s:5} | {e['trecho'][:70]}")
