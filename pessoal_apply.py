#!/usr/bin/env python3
"""Aplica o overlay de vida pessoal (pessoal.json) ao dataset.json.

O overlay e manual: dados pessoais informados pelo Charles (familia), sem fonte
documental. Ele vive num arquivo separado para que build_dataset.py (que
reconstroi o dataset a partir das fontes oficiais) nao os apague: rode este
script depois do build_dataset.py e antes do build.py.

Estrutura de pessoal.json:
    { "<id-do-registro>": { "esposa": "...", "filhos": ["..."], "nota": "..." } }

Idempotente: reescreve o campo `pessoal` de todos os registros a partir do
overlay (quem sai do overlay perde o campo). Falha alto se um id nao existir no
dataset -- melhor quebrar do que gravar dado pessoal no registro errado.
"""

from pathlib import Path
import json
import sys

BASE = Path(__file__).resolve().parent
OVERLAY = BASE / "pessoal.json"
DATASET = BASE / "dataset.json"


def main() -> int:
    if not OVERLAY.is_file():
        print(f"aviso: overlay de vida pessoal ausente ({OVERLAY.name})")
        return 0

    pessoal = json.loads(OVERLAY.read_text(encoding="utf-8"))
    dados = json.loads(DATASET.read_text(encoding="utf-8"))
    if not isinstance(dados, list):
        print("ERRO: dataset.json nao e uma lista", file=sys.stderr)
        return 1

    por_id = {str(m.get("id") or ""): m for m in dados}

    # limpa o campo em todos (idempotencia: tirar alguem do overlay tira do dataset)
    for m in dados:
        m.pop("pessoal", None)

    aplicados = 0
    for pid, info in pessoal.items():
        alvo = por_id.get(pid)
        if alvo is None:
            print(f"ERRO: id nao encontrado no dataset: {pid}", file=sys.stderr)
            return 1
        limpo = {}
        for campo in ("esposa", "esposo", "filhos", "nota"):
            valor = info.get(campo)
            if isinstance(valor, list):
                valor = [str(v).strip() for v in valor if str(v).strip()]
            elif valor is not None:
                valor = str(valor).strip()
            if valor:
                limpo[campo] = valor
        if not limpo:
            print(f"ERRO: overlay vazio para {pid}", file=sys.stderr)
            return 1
        alvo["pessoal"] = limpo
        aplicados += 1
        print(f"pessoal: {alvo.get('nome')} <- {', '.join(limpo.keys())}")

    # mesma formatacao do build_dataset.py: compacto, uma linha, UTF-8
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    atual = DATASET.read_text(encoding="utf-8").strip()
    if texto != atual:
        DATASET.write_text(texto, encoding="utf-8")

    print(f"overlay de vida pessoal: {aplicados} registro(s) aplicado(s) em {len(dados)} membros")
    return 0


if __name__ == "__main__":
    sys.exit(main())
