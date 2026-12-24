# Membros MPPE — app de consulta (iPhone)

App web (PWA) para consultar o **Quadro Geral de Membros do MPPE**: nome, cargo, promotoria,
telefone com link de WhatsApp, e-mail, foto do acervo (quando existe) e foto 3×4 própria
(opcional, guardada só no aparelho).

- **Abrir:** https://chlima123.github.io/membros-mppe-app/
- **Instalar no iPhone:** Safari → Compartilhar → *Adicionar à Tela de Início*.
- Funciona offline depois do primeiro acesso (service worker; as fotos também ficam em cache).

## Dados

`dataset.json` — **470 membros** (74 cargos vagos excluídos), cruzando quatro fontes do vault `chlima123`:

| Campo | Fonte |
|---|---|
| nome, cargo, promotoria, entrância, circunscrição | Quadro Geral de Membros (portal MPPE, 4 telas de 18/11/2026) |
| telefone + WhatsApp | AMPPE 2026 (558 registros), com a Corregedoria-Geral como fallback; os 11 empossados de 19/11/2026 vêm do Diretório de contatos da posse (MPPE/Gestão de Pessoas, 19/11/2026 — matrícula, promotoria, telefone e foto), aplicado pelo overlay `contatos_2026-11-25.json`; os permutantes de 06/10/2026 e de 17/08/2026 também entram por overlay (o mesmo overlay corrige a matrícula de quem a fonte de contato não trouxe) |
| e-mail | export do diretório de usuários MPPE (30/01/2026, 469 registros) |
| nascimento, antiguidade, carreira | listas de antiguidade do CSMP (data-base 14/10/2026) |
| `foto` | acervo Bublup + caderno do Evernote + diretório da posse de 19/11/2026 + montagens da turma 3 do estágio probatório (30/11/2026) — `fotos/<id>.jpg` |

`build_dataset.py` reconstrói o `dataset.json` a partir das fontes (roda no Mac, com o vault montado).
Quem tomou posse **depois** do retrato do Quadro — ou entrou por permuta nacional e deixou o cargo como
VAGO na captura — entra por um overlay de entrada (nome + comarca + `causa`; o build preenche o cargo
que estava VAGO e falha se não houver vaga, em vez de inventar registro). Hoje:

- `posse_2026-11-19.json` — 11 promotores de 1ª Entrância (Portarias PGJ 3.947 a 3.957/2026, DOE de 19/11/2026);
- `entradas_2026-10-06_permuta.json` — permutas nacionais com efeitos em 06/10/2026: Larrice Luz Carvalho,
  MPMG→MPPE, 2ª PJ de Defesa da Cidadania de Garanhuns (Portaria PGJ 3.357/2026) e Lucas Ramos Carvalho,
  MPSE→MPPE, 1ª PJ de Floresta (Portaria PGJ 3.356/2026).
`build.py` embute o JSON em `index.html` a partir de `app_template.html` e, no mesmo passo,
regenera a lista de fotos precacheadas no `sw.js`.

## Fotos do acervo

`tools/fotos_build.py` lê a pasta de origem (no Mac:
`~/Documents/ChatGPT/hermes_apps_factory/fotos_mppe`), recorta cada foto em quadrado 400×400
centrado no rosto e grava `fotos/<id>.jpg`, preenchendo o campo `foto` do `dataset.json`.

São **duas origens** na mesma pasta, com precedência para a primeira:

1. **Acervo Bublup** — retratos com o nome do membro no próprio nome do arquivo (16 aplicados).
2. **Caderno "Membros MPPE" do Evernote** — um arquivo `evernote_<hash>.png` por nota do membro
   (32 aplicados). O nome **não** está no arquivo: vem do título da nota correspondente e vive no
   dicionário `MAP_EVERNOTE`. Um mesmo membro pode aparecer nas duas origens (ex.: Ariano Tercio
   Silva de Aguiar); nesse caso vale o retrato do Bublup.

- Só entram arquivos que **são foto de rosto**: as duas pastas misturam retratos com PDFs de
  correição, ANEXO II da Corregedoria, prints de jornal/WhatsApp/Diário Oficial e tabelas com
  vários retratos. Esses ficam no dicionário `SKIP`, com o motivo (hoje: 48 aplicadas pelo
  script, 37 ignoradas).
- A miniatura de uma nota do Evernote pode **não** ser o retrato do membro: já apareceu página do
  Diário Oficial, bilhete manuscrito e até **imagem imprópria** (nota "ANTONIO CARLOS ARAUJO",
  marcada no `SKIP` como não publicável). Todo arquivo novo passa por conferência visual antes de
  entrar — nunca aplique a miniatura só porque o nome da nota confere.
- O casamento foto → membro é **explícito** (`MAP`), conferido um a um; `APELIDOS` registra os
  casos em que o nome do arquivo difere do nome do quadro (ex.: "Carolina Gurgel Maia" ×
  "CAROLINA GURGEL LIMA").
- Recortes fora do padrão (selfie com duas pessoas, retrato largo) têm ajuste manual em `CROP`.
- Depois de rodar o script: `python3 tools/merge_dataset.py` (restampa `foto` de TODA foto em
  `fotos/`, inclusive as que entraram por outro caminho) e `python3 build.py`; então `validate.py`.
- **Limpeza de órfãos**: `fotos_build.py` só apaga arquivo cujo nome não é o id de nenhum
  registro. Antes ele apagava quem não estava no `MAP` e levou junto as 10 fotos da posse
  (30/11/2026) — foto de membro pode entrar por posse/overlay, não só pelo `MAP`.

### Turma 3 do estágio probatório (16 promotores)

`tools/fotos_turma3.py` cobre o lote que chegou como **6 montagens de tabela** (`NOME | IMAGEM`,
três retratos por imagem), guardadas em
`~/Documents/ChatGPT/hermes_apps_factory/fotos_mppe_turma3_2026`. Diferente do `fotos_build.py`,
que trata um arquivo = uma pessoa, aqui cada arquivo tem 1–3 células: o script traz a coluna da
foto (`x0/x1`) e as faixas de linha (`y0/y1`) de cada montagem, recorta a margem branca/borda da
tabela e fecha o quadrado com `lado = min(largura, altura)` a 32% da altura (padrão dos retratos
3×4). Grava nos **dois** apps: `fotos/` deste repo e `fotos/` do
`estagio-probatorio-turma3-2026` (Vercel), que assim publicam a mesma foto.
`python3 tools/fotos_turma3.py --check` compara o disco com o recorte (idempotência; a comparação
tolera até 32 níveis de diferença por causa do JPEG q=86, mas acusa deslocamento de enquadramento).

Fotos enviadas pelo usuário não saem do aparelho: ficam em IndexedDB, por membro, e vencem a foto
do acervo. Se o arquivo da foto do acervo falhar, o avatar volta para as iniciais e a ficha volta
para o placeholder (nada de imagem quebrada).

## Cobertura verificada

- 470 membros (não 544 cargos: 74 estão vagos)
- 469 com telefone; 469 com link de WhatsApp; 451 com e-mail
- 74 com foto do acervo (48 do acervo Bublup/Evernote + 10 do diretório da posse de 19/11/2026 +
  16 da turma 3 do estágio probatório, enviadas em 30/11/2026; JÉSSICA DE JESUS ALMEIDA é a única
  dos 11 empossados sem foto no material); os demais mostram as iniciais no avatar
- 11 telefones marcados **não confirmados** (6 com número repetido em mais de um cadastro na fonte +
  5 empossados cujo contato o diretório da posse assinala com asterisco, por ter sido atribuído a partir de
  apelido/nome abreviado: Ozenilda da Conceição Neves, Jéssica de Jesus Almeida, Francisco Heriberto Araújo
  Pereira Neto, Jéssica Louise Bezerra Varela e Tamara Lopes de Moraes Chezzi)
- 1 sem telefone — PAULO BARBOSA DE ALMEIDA FILHO (4º PJ de Serra Talhada, permuta MPAL→MPPE em 06/10/2026):
  não consta do AMPPE de ago/2026, da Corregedoria (31/08/2026), do export de janeiro nem dos Contatos Google;
  os 11 empossados em 19/11/2026 e os demais permutantes entraram pelos overlays de entrada + de contatos
- 19 sem e-mail (os 11 novos + os recém-chegados por permuta, fora do export de janeiro)
- 1 link de WhatsApp em grafia divergente do telefone (ANA JOEMIA MARQUES DA ROCHA): o telefone exibido é
  o do cadastro (`081 999768606`), mas a conta de WhatsApp dela está registrada na forma antiga de 8 dígitos
  (`+55 81 9976-8606`) — o link com os 9 dígitos abria o alerta "este número não está no WhatsApp". A ficha
  do app mostra a ressalva "Conversa no WhatsApp na conta +55 81 9976-8606".
- entrância: 1ª = 61, 2ª = 131 (+1 registro grafado "2º" na fonte), 3ª = 222, 2ª Instância = 55

## Estrutura

```
app_template.html      # UI (dados entram pelo marcador __DATA_JSON__)
build.py               # template + dataset.json -> index.html (+ precache de fotos no sw.js)
dataset.json           # 470 registros
build_dataset.py       # extrai/cruza as fontes do vault
posse_2026-11-19.json  # overlay das posses posteriores ao retrato do Quadro
entradas_2026-10-06_permuta.json # overlay da entrada por permuta nacional (MPMG e MPSE -> MPPE)
entradas_2026-11-25_permuta.json # overlay dos permutantes IRANILDO (Arcoverde) e PAULO BARBOSA (Serra Talhada)
contatos_2026-11-24.json # overlay de contato/matrícula por id (quem está fora do AMPPE/export)
contatos_2026-11-25.json # overlay de contato do permutante de 17/08/2026 (IRANILDO)
pessoal.json           # overlay de vida pessoal (família) por id -- manual, sem fonte documental
pessoal_apply.py       # aplica pessoal.json ao dataset.json (rodar entre build_dataset.py e build.py)
tools/fotos_build.py   # fotos do acervo (Bublup + Evernote) -> fotos/ + campo `foto`
tools/fotos_turma3.py  # fotos da turma 3 (montagens NOME|IMAGEM) -> fotos/ dos dois apps
fotos/                 # 74 fotos 400x400 (avatar e ficha; 48 do acervo + 10 da posse + 16 da turma 3)
index.html             # app publicado (gerado)
manifest.webmanifest   # PWA
sw.js                  # cache offline (index + ícones + fotos)
validate.py            # validação em navegador real (Playwright, perfil iPhone; MPPE_SENHA=<senha> testa o portão, MPPE_APP_BASE=<url> troca o alvo)
icon-180.png / icon-512.png
```

## Vida pessoal (overlay manual)

O cartão **Vida pessoal** da ficha (esposa/esposo, filho(s) e uma nota) só aparece para quem está no
`pessoal.json` — `{ "<id>": { "esposa": "...", "filhos": ["..."], "nota": "..." } }`. É dado informado
pelo Charles, **sem fonte documental**, então fica fora do `build_dataset.py` (que reconstrói o dataset
a partir das fontes oficiais) e entra por `pessoal_apply.py`, que reescreve o campo `pessoal` de todos os
registros a partir do overlay e falha alto se um id não existir no dataset. Ordem de build:
`build_dataset.py` → `pessoal_apply.py` → `build.py`.

## Portão de senha

`app_template.html` abre num portão de senha (bloco `.lock` + `LOCK_HASH`) antes de mostrar o app; o
desbloqueio fica em `localStorage['mppe_unlock_v1']`. A senha **não** está escrita no arquivo: o código
guarda só o FNV-1a de `"mppe|" + senha`, e a comparação é feita em JS.

Limite conhecido: é página estática (GitHub Pages, repo público) — o portão barra acesso casual, mas
quem abrir o código-fonte ou o `dataset.json` no repositório vê os dados. Trocar a senha = recalcular o
hash e substituir `LOCK_HASH` no template (depois rodar `build.py`).
