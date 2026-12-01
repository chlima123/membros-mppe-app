#!/usr/bin/env python3
"""Fotos dos 16 promotores da Turma 3 (estágio probatório 2025-2027) nos dois apps.

Fonte: 6 montagens de tabela (NOME | IMAGEM) enviadas pelo Charles em 30/11/2026,
salvas em /Users/chlima/Documents/ChatGPT/hermes_apps_factory/fotos_mppe_turma3_2026
(uma linha por foto, três fotos por montagem; a de Vinícius tem uma só).

Cada célula é recortada: tira a margem branca/borda da tabela, e o quadrado é
`lado = min(largura, altura)` ancorado a 32% da altura (padrão dos retratos 3x4
deste acervo). Saída 400x400 JPEG, nome = id do registro no dataset.

Grava em DOIS destinos (os dois apps publicados com a mesma foto):
  ~/vercel-deploys/membros-mppe-app/fotos/<id>.jpg        (GitHub Pages)
  ~/vercel-deploys/estagio-probatorio-turma3-2026/fotos/<id>.jpg  (Vercel)

Depois de rodar:
  membros-mppe-app: python3 tools/merge_dataset.py && python3 build.py && python3 validate.py
  estagio:          python3 build.py && python3 verify.py

Uso: python3 tools/fotos_turma3.py [--check]
  --check  não grava; compara o que está no disco com o recorte (prova idempotência)
"""
import os
import sys

from PIL import Image

SRC = "/Users/chlima/Documents/ChatGPT/hermes_apps_factory/fotos_mppe_turma3_2026"
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINOS = [
    os.path.join(APP, "fotos"),
    "/Users/chlima/vercel-deploys/estagio-probatorio-turma3-2026/fotos",
]
SIZE = 400

# arquivo: (x0, x1, [(y0, y1), ...], [ids na ordem das linhas])
# x0/x1 = coluna da foto (borda da tabela a borda); y = faixas das linhas.
TABELAS = [
    ("01_vinicius_valentim_almeida.jpg", 435, 682,
     [(1, 203)], ["vinicius-valentim-almeida"]),
    ("02_roane_roosevelt_victor.jpg", 480, 714,
     [(23, 220), (221, 434), (436, 619)],
     ["roane-melo-bezerra", "roosevelt-oliveira-de-melo-neto",
      "victor-fernando-santos-de-brito"]),
    ("03_mateus_hilen_gustavo.jpg", 429, 677,
     [(1, 232), (235, 427), (429, 618)],
     ["mateus-de-souza-alves-cavalcanti", "hilen-correia-santos",
      "gustavo-adriao-gomes-da-silva-franca"]),
    ("04_leandro_licio_marcel.jpg", 446, 694,
     [(18, 247), (250, 459), (462, 659)],
     ["leandro-leitao-noronha", "licio-paes-rodrigues-filho",
      "marcel-gustavo-correa"]),
    ("05_felipe_ilanna_joao_marcos.jpg", 434, 682,
     [(1, 200), (202, 403), (405, 604)],
     ["felipe-de-almeida-cardoso", "ilanna-diniz-martins",
      "joao-marcos-conserva-feitoza"]),
    ("06_bruna_izabella_carlos.jpg", 447, 681,
     [(111, 340), (342, 586), (588, 799)],
     ["bruna-de-macedo-breda", "izabella-alves-de-souza",
      "carlos-henrique-freitas-dos-santos"]),
]


def recorta(img, y0, y1, x0, x1):
    cell = img.crop((x0, y0, x1, y1))
    a = cell.convert("L")
    linhas = [y for y in range(cell.height) if sum(1 for px in a.crop((0, y, cell.width, y + 1)).getdata() if px < 245) > 2]
    colunas = [x for x in range(cell.width) if sum(1 for px in a.crop((x, 0, x + 1, cell.height)).getdata() if px < 245) > 2]
    if not linhas or not colunas:
        raise SystemExit("célula vazia")
    t, b = max(0, linhas[0] - 2), min(cell.height, linhas[-1] + 3)
    l, r = max(0, colunas[0] - 2), min(cell.width, colunas[-1] + 3)
    rosto = cell.crop((l, t, r, b))
    w, h = rosto.size
    lado = min(w, h)
    cx = (w - lado) // 2
    cy = max(0, min(h - lado, int(h * 0.32) - lado // 2))
    return rosto.crop((cx, cy, cx + lado, cy + lado)).resize((SIZE, SIZE), Image.LANCZOS)


def main():
    check = "--check" in sys.argv
    total = 0
    for nome, x0, x1, faixas, ids in TABELAS:
        img = Image.open(os.path.join(SRC, nome)).convert("RGB")
        assert len(faixas) == len(ids), nome
        for (y0, y1), rid in zip(faixas, ids):
            sq = recorta(img, y0, y1, x0, x1)
            for destino in DESTINOS:
                if not os.path.isdir(destino):
                    print(f"  (destino ausente, ignorado: {destino})")
                    continue
                p = os.path.join(destino, rid + ".jpg")
                if check:
                    if not os.path.isfile(p):
                        print(f"FALTA {p}")
                    else:
                        atual = Image.open(p).convert("RGB")
                        if atual.size != (SIZE, SIZE):
                            print(f"TAMANHO {p} {atual.size}")
                        else:
                            # JPEG é lossy: compara pixels com tolerância
                            pa, pb = atual.load(), sq.load()
                            dif = max(abs(pa[x, y][c] - pb[x, y][c])
                                      for x in range(0, SIZE, 7)
                                      for y in range(0, SIZE, 7) for c in range(3))
                            # 86 de qualidade erra até ~15 no contorno do rosto; um recorte
                            # deslocado passa de 60 — 32 separa ruído de erro de enquadramento.
                            if dif > 32:
                                print(f"DIVERGE {p} (dif máxima {dif})")
                else:
                    sq.save(p, quality=86, optimize=True, progressive=True)
            total += 1
    print(f"{total} fotos {'conferidas' if check else 'gravadas'} em {len(DESTINOS)} destinos")


if __name__ == "__main__":
    main()
