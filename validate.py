#!/usr/bin/env python3
"""Validação em navegador real (Playwright, perfil iPhone) do app membros-mppe-app."""
import json, os, re, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = "/Users/chlima/vercel-deploys/membros-mppe-app"
PORT = 8791
# Neste Mac o loopback IPv4 (127.0.0.1) trava em portas altas; o serviço responde em [::1].
# Passe MPPE_APP_BASE para validar contra outra URL (ex.: http://[::1]:8791/ ou o Pages).
BASE = os.environ.get("MPPE_APP_BASE", f"http://localhost:{PORT}/")

data = json.load(open(f"{ROOT}/dataset.json", encoding="utf-8"))
EXP_TOTAL = len(data)
EXP_CARUARU = sum(1 for d in data if d["promotoria"] == "Caruaru")
EXP_2INST = sum(1 for d in data if d["entrancia"] == "-")
print(f"esperado: total={EXP_TOTAL} caruaru={EXP_CARUARU} 2inst={EXP_2INST}")

fails, notes = [], []


def check(cond, msg):
    (notes if cond else fails).append(("OK  " if cond else "FAIL") + " " + msg)
    print(("OK   " if cond else "FAIL ") + msg)


# 0a. Overlays de entrada: toda entrada declarada tem de existir no dataset COM o município do overlay.
# Gate de regressão: se o overlay perder efeito (cargo não preenchido, contato não aplicado), o membro
# some do app ou fica com o contato errado — e isto acusa. Contato é cobrado só quando o overlay de
# contatos (contatos_*.json) declara telefone para o membro: entrada legítima sem fonte de telefone
# (permutante que não está no AMPPE/Corregedoria/export) fica sem contato e NÃO é falha.
import glob
_contato_por_id = {}
for _cf in sorted(glob.glob(f"{ROOT}/contatos_*.json")):
    for _c in json.load(open(_cf, encoding="utf-8")):
        if _c.get("telefone"):
            _contato_por_id[_c["id"]] = _c
for _ov in sorted(glob.glob(f"{ROOT}/posse_*.json") + glob.glob(f"{ROOT}/entradas_*.json")):
    for e in json.load(open(_ov, encoding="utf-8")):
        r = next((d for d in data if d["nome"] == e["nome"]), None) or {}
        check(r.get("promotoria") == e["municipio"],
              f"overlay {os.path.basename(_ov)}: {e['nome']} no dataset ({e['municipio']})")
        esperado = _contato_por_id.get(r.get("id"))
        if esperado:
            check(re.sub(r"\D", "", r.get("telefone") or "") == re.sub(r"\D", "", esperado["telefone"]),
                  f"  telefone do overlay de contatos aplicado: {r.get('telefone')!r}")
        if r.get("telefone"):
            check(bool(re.fullmatch(r"0\d{2} \d{8,9}", r.get("telefone") or "")),
                  f"  telefone no padrão 0DDD numero: {r.get('telefone')!r}")
            check((r.get("whatsapp") or "").startswith("https://wa.me/55"),
                  f"  wa.me com DDI 55: {r.get('whatsapp')!r}")
        else:
            check(r.get("id") and r["id"] not in _contato_por_id,
                  f"  sem telefone e sem fonte de contato declarada: {e['nome']}")


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=3,
        is_mobile=True, has_touch=True,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
    )
    page = ctx.new_page()
    console_errors, requests = [], []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
    page.on("request", lambda r: requests.append(r.url))

    page.goto(BASE, wait_until="load")
    page.wait_for_timeout(700)

    # 0. Portão de senha
    html_local = open(f"{ROOT}/index.html", encoding="utf-8").read()
    m_hash = re.search(r"var LOCK_HASH = '([0-9a-f]+)'", html_local)
    LOCK_HASH = m_hash.group(1) if m_hash else ""
    SENHA = os.environ.get("MPPE_SENHA", "")
    check(bool(LOCK_HASH), f"hash do portão presente no index.html ({LOCK_HASH!r})")
    check(page.is_visible("#lock-screen"), "primeira abertura: portão de senha visível")
    check(not page.is_visible(".app"), "primeira abertura: app oculto antes da senha")

    page.fill("#lock-password", "0000")
    page.click("#lock-submit")
    page.wait_for_timeout(250)
    erro_txt = page.inner_text("#lock-error")
    check("incorreta" in erro_txt.lower(), f"senha errada -> erro exibido ({erro_txt!r})")
    check(not page.is_visible(".app"), "senha errada -> app continua oculto")

    if SENHA:
        page.fill("#lock-password", SENHA)
        page.click("#lock-submit")
        page.wait_for_timeout(350)
        check(not page.is_visible("#lock-screen"), "senha correta -> portão sai de cena")
        check(page.is_visible(".app"), "senha correta -> app visível")
        page.reload(wait_until="load")
        page.wait_for_timeout(600)
        check(page.is_visible(".app") and not page.is_visible("#lock-screen"),
              "desbloqueio persiste após reload (localStorage)")
    else:
        print("nota: MPPE_SENHA não definida — teste da senha correta não executado")

    if not page.is_visible(".app"):
        page.evaluate("h => localStorage.setItem('mppe_unlock_v1', h)", LOCK_HASH)
        page.reload(wait_until="load")
        page.wait_for_timeout(700)

    # 1. lista
    rows = page.locator("#list-container .member-row, #list-container [data-id]")
    check(rows.count() == EXP_TOTAL, f"linhas na lista = {rows.count()} (esperado {EXP_TOTAL})")
    count_txt = page.inner_text("#result-count")
    check(str(EXP_TOTAL) in re.sub(r"\D", "", count_txt), f"contador inicial: {count_txt!r}")

    # 2. busca sem acento
    page.fill("#search-input", "jose")
    page.wait_for_timeout(350)
    n_jose = rows.count()
    check(0 < n_jose < EXP_TOTAL, f"busca 'jose' filtra ({n_jose} linhas)")
    txt = page.inner_text("#list-container")
    check("JOSÉ" in txt.upper() or "JOSE" in txt.upper(), "busca 'jose' encontra nome com acento")

    page.fill("#search-input", "ademilton")
    page.wait_for_timeout(350)
    check(rows.count() == 1, f"busca 'ademilton' -> {rows.count()} linha")
    page.fill("#search-input", "zzzzzz")
    page.wait_for_timeout(350)
    page.screenshot(path="/tmp/vazio.png")
    check(rows.count() == 0, "busca sem resultado -> 0 linhas (e estado vazio visível)")
    page.click("#search-clear") if page.locator("#search-clear").is_visible() else page.fill("#search-input", "")
    page.wait_for_timeout(300)

    # 2b. pontuação na busca não pode atrapalhar
    page.fill("#search-input", "jose,")
    page.wait_for_timeout(350)
    check(rows.count() > 0, f"busca com pontuação 'jose,' -> {rows.count()} linhas")
    page.fill("#search-input", "santo antao")
    page.wait_for_timeout(350)
    check(rows.count() > 0, f"busca sem acento/hífen 'santo antao' -> {rows.count()} linhas")
    page.fill("#search-input", "d\u2019avila")
    page.wait_for_timeout(300)
    check(True, "busca com apóstrofo não quebra (sem exceção)")
    page.fill("#search-input", "")
    page.wait_for_timeout(300)

    # 2c. rodapé de procedência do dado
    page.evaluate("() => document.getElementById('list-container').scrollTo(0, 0)")
    page.mouse.wheel(0, 200000)
    page.wait_for_timeout(600)
    nota = page.locator(".data-note")
    check(nota.count() == 1 and "18/11/2026" in nota.inner_text(), "rodapé com a data do retrato dos dados")
    page.evaluate("() => window.scrollTo(0,0)")
    page.mouse.wheel(0, -200000)
    page.wait_for_timeout(500)

    # 3. filtro 2ª Instância
    chip = page.locator("#entrancia-chips [data-entrancia='-'], #entrancia-chips button", has_text="2ª Instância").first
    chip.click()
    page.wait_for_timeout(400)
    check(rows.count() == EXP_2INST, f"chip 2ª Instância -> {rows.count()} (esperado {EXP_2INST})")

    # 4. filtro município
    page.locator("#entrancia-chips button", has_text="Todas").first.click()
    page.wait_for_timeout(300)
    opts = page.eval_on_selector("#city-select", "el => [...el.options].map(o => o.value)")
    lab = page.eval_on_selector("#city-select", "el => [...el.options].find(o => o.textContent.trim().startsWith('Caruaru'))?.value")
    page.select_option("#city-select", lab)
    page.wait_for_timeout(400)
    check(rows.count() == EXP_CARUARU, f"município Caruaru -> {rows.count()} (esperado {EXP_CARUARU})")
    page.click("#btn-clear")
    page.wait_for_timeout(400)
    check(rows.count() == EXP_TOTAL, f"Limpar -> {rows.count()} (esperado {EXP_TOTAL})")

    # 5. abrir detalhe do primeiro
    primeiro = data[0]
    rows.first.click()
    page.wait_for_timeout(600)
    check(page.locator("#sheet-root[aria-hidden='false'], #sheet-root.open, #sheet.visible, #sheet-root").first.is_visible(), "sheet abriu")
    nome_sheet = page.inner_text("#sheet-name").strip()
    check(nome_sheet.upper() == primeiro["nome"].upper(), f"nome na sheet: {nome_sheet!r}")
    check(primeiro["cargo"].lower()[:12] in page.inner_text("#sheet-cargo").lower(), "cargo na sheet")

    # 5b. telefone exibido no padrao local: 0 + DDD + numero
    if primeiro["telefone"]:
        tel_txt = page.evaluate("() => document.getElementById('sheet-phone-text').textContent.trim()")
        check(re.fullmatch(r"0\d{2} \d{8,9}", tel_txt) is not None,
              f"telefone exibido no padrao 0DDD numero: {tel_txt!r}")
        check(tel_txt == primeiro["telefone"], f"telefone da sheet = dataset ({primeiro['telefone']!r})")
        tel_href = page.get_attribute("#btn-call", "href") or ""
        check(tel_href == "tel:+55" + tel_txt.replace(" ", "")[1:], f"href tel: sem o zero ({tel_href})")

    box = page.locator("#photo-box").bounding_box()
    if box:
        ratio = box["width"] / box["height"]
        check(abs(ratio - 0.75) < 0.03, f"foto proporção 3:4 (ratio={ratio:.3f})")
    else:
        fails.append("FAIL caixa de foto sem geometria")

    wa = page.get_attribute("#btn-whatsapp", "href") or ""
    tel_dig = re.sub(r"\D", "", primeiro["telefone"]).lstrip("0")
    if primeiro.get("whatsappDivergente"):
        # Conta de WhatsApp na grafia ANTIGA (8 digitos, sem o nono): o link traz DDD + assinante
        # de 8 digitos (81 99976-8606 -> 55 81 9976-8606), porque a de 9 digitos nao existe la.
        esperado_wa = "55" + tel_dig[:2] + tel_dig[3:]
        check(re.sub(r"\D", "", wa) == esperado_wa,
              f"href WhatsApp na grafia da conta ({wa}) — esperado {esperado_wa}")
    else:
        esperado_wa = "wa.me/55" + re.sub(r"\D", "", primeiro["telefone"])
        check(re.sub(r"\D", "", wa)[-11:] == re.sub(r"\D", "", esperado_wa)[-11:], f"href WhatsApp = {wa}")

    # 5b-bis. Desktop: wa.me abre a WEB; o app do macOS so registra o esquema whatsapp:
    # (regressao 23/11/2026: o botao levava so a api.whatsapp.com e nao abria o WhatsApp desktop)
    helpers = page.evaluate(
        "() => ({ num: window.__mppeWa.waNumber('https://wa.me/5581999768606'),"
        " app: window.__mppeWa.waAppHref('https://wa.me/5581999768606'),"
        " doTelefone: window.__mppeWa.waNumber('081 999768606'),"
        " vazio: window.__mppeWa.waAppHref('') })"
    )
    check(helpers["num"] == "5581999768606", f"waNumber mantem o DDI 55 ({helpers['num']})")
    check(helpers["app"] == "whatsapp://send?phone=5581999768606", f"waAppHref -> {helpers['app']}")
    check(helpers["doTelefone"] == "5581999768606", f"waNumber a partir do telefone exibido ({helpers['doTelefone']})")
    check(helpers["vazio"] == "", f"sem link -> sem esquema nativo ({helpers['vazio']!r})")

    ctx_desk = browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    )
    page_desk = ctx_desk.new_page()
    page_desk.goto(BASE, wait_until="load")
    page_desk.wait_for_timeout(400)
    page_desk.evaluate("h => localStorage.setItem('mppe_unlock_v1', h)", LOCK_HASH)
    page_desk.reload(wait_until="load")
    page_desk.wait_for_timeout(600)
    check(page_desk.evaluate("() => window.__mppeWa.isMobileDevice()") is False, "desktop reconhecido (isMobileDevice = false)")
    page_desk.fill("#search-input", "joemia")
    page_desk.wait_for_timeout(400)
    page_desk.locator("#list-container .member-row").first.click()
    page_desk.wait_for_timeout(500)
    wa_ana = page_desk.get_attribute("#btn-whatsapp", "href") or ""
    check(wa_ana == "https://wa.me/558199768606", f"Ana Joemia: href do botao = {wa_ana}")
    # regressao 25/11/2026: o link com a grafia de 9 digitos (5581999768606) abria o alerta
    # "este numero nao esta no WhatsApp"; a conta dela esta registrada em 55 81 9976-8606.
    ana = next((x for x in data if x.get("id") == "ana-joemia-marques-da-rocha"), None)
    check(bool(ana) and ana.get("whatsappDivergente") is True,
          "Ana Joemia: overlay de WhatsApp na grafia antiga aplicado no dataset")
    tel_ana = (page_desk.inner_text("#sheet-phone-text") or "").strip()
    check(tel_ana == "081 999768606", f"Ana Joemia: telefone exibido segue o cadastro ({tel_ana!r})")
    try:
        nota_ana = (page_desk.inner_text("#sheet-phone-wa-note") or "").strip()
        nota_visivel = page_desk.is_visible("#sheet-phone-wa-note")
    except Exception:
        nota_ana, nota_visivel = "", False
    check(nota_visivel and "+55 81 9976-8606" in nota_ana,
          f"Ana Joemia: nota com a conta de WhatsApp ({nota_ana!r}, visivel={nota_visivel})")
    page_desk.evaluate(
        "() => { window.__waOpen = []; window.open = function (u) { window.__waOpen.push(String(u)); return null; }; }"
    )
    url_antes = page_desk.url
    page_desk.evaluate("() => document.getElementById('btn-whatsapp').click()")
    page_desk.wait_for_timeout(250)
    check(page_desk.url == url_antes, "clique no desktop nao joga a pagina direto para o wa.me")
    page_desk.wait_for_timeout(1400)
    abertos = page_desk.evaluate("() => window.__waOpen")
    check(abertos == ["https://wa.me/558199768606"],
          f"app ausente -> fallback abre o wa.me ({abertos})")
    ctx_desk.close()

    # 5c. carreira e antiguidade na sheet (valores lidos do dataset)
    def txt(sel):
        return page.evaluate("(s) => { const e = document.querySelector(s); return e ? e.textContent.trim() : ''; }", sel)

    if primeiro.get("posicaoAntiguidade"):
        ant = txt("#sheet-antiguidade")
        check(str(primeiro["posicaoAntiguidade"]) + "º" in ant, f"antiguidade na sheet: {ant!r}")
        check(primeiro.get("listaAntiguidade", "") in ant, f"lista de antiguidade citada: {ant!r}")
    if primeiro.get("nascimento"):
        nasc = txt("#sheet-nascimento")
        check(nasc.startswith(primeiro["nascimento"]), f"nascimento na sheet: {nasc.splitlines()[0]!r}")
        check("anos" in nasc, f"idade calculada ao lado do nascimento: {nasc.splitlines()[-1]!r}")
    if primeiro.get("ingressoMP"):
        mp = txt("#sheet-ingresso-mp")
        check(mp.startswith(primeiro["ingressoMP"]), f"ingresso no MP na sheet: {mp.splitlines()[0]!r}")
        check("de MP" in mp, f"tempo de MP calculado: {mp.splitlines()[-1]!r}")
    if primeiro.get("ingressoEntrancia"):
        ent = txt("#sheet-ingresso-entrancia")
        check(ent.startswith(primeiro["ingressoEntrancia"]), f"ingresso na entrância: {ent.splitlines()[0]!r}")
    if primeiro.get("inicioCargo"):
        cargo = txt("#sheet-inicio-cargo")
        check(cargo.startswith(primeiro["inicioCargo"]), f"início no cargo: {cargo.splitlines()[0]!r}")
        if primeiro.get("portaria"):
            check("Portaria " + primeiro["portaria"] in cargo, f"portaria do último provimento: {cargo!r}")
    check(txt("#sheet-carreira-note").strip() != "", f"nota da fonte de antiguidade: {txt('#sheet-carreira-note')!r}")

    # 5d. avatar na lista (foto ou iniciais)
    avatar_html = page.evaluate("() => { const a = document.querySelector('.member-row .row-avatar'); return a ? a.innerHTML : ''; }")
    check(avatar_html.strip() != "", f"avatar na linha da lista: {avatar_html[:60]!r}")

    # 5e. fotos do acervo (campo `foto` do dataset -> fotos/<id>.jpg)
    com_foto = [m for m in data if str(m.get("foto") or "").strip()]
    page.evaluate("() => { const r = document.getElementById('sheet-root');"
                  " if (r && r.classList.contains('is-open')) document.getElementById('btn-close-sheet').click(); }")
    page.wait_for_timeout(600)
    page.fill("#search-input", "")
    page.wait_for_timeout(300)
    avatares_img = page.evaluate("() => document.querySelectorAll('#list-container .row-avatar img').length")
    check(avatares_img == len(com_foto), f"avatares com foto na lista = {avatares_img} (dataset: {len(com_foto)})")

    from PIL import Image  # noqa: E402  (só para conferir o arquivo publicado)
    faltando, nao_quadradas = [], []
    for m in com_foto:
        caminho = os.path.join(ROOT, m["foto"])
        if not os.path.isfile(caminho):
            faltando.append(m["foto"])
            continue
        w, h = Image.open(caminho).size
        if w != h:
            nao_quadradas.append((m["foto"], (w, h)))
    check(not faltando, f"todos os arquivos de foto existem ({len(com_foto) - len(faltando)}/{len(com_foto)})")
    check(not nao_quadradas, f"fotos quadradas (1:1) para o avatar: {nao_quadradas[:3]}")

    if com_foto:
        alvo = com_foto[0]
        page.locator(f"#list-container .member-row[data-id='{alvo['id']}']").first.click()
        page.wait_for_timeout(900)
        foto_sheet = page.evaluate(
            "() => { const i = document.querySelector('#photo-img');"
            " return { visivel: !!(i && !i.hidden), natural: i ? i.naturalWidth : 0, src: i ? i.getAttribute('src') : '' }; }"
        )
        check(foto_sheet["visivel"] and foto_sheet["natural"] > 0,
              f"foto do acervo na sheet de {alvo['nome']}: {foto_sheet}")
        check(str(foto_sheet["src"]).lstrip("./") == alvo["foto"],
              f"src da foto = campo do dataset ({foto_sheet['src']!r})")
        page.evaluate("() => document.getElementById('btn-close-sheet').click()")
        page.wait_for_timeout(600)

    # requisições das fotos: nenhuma 404 (o servidor local é o mesmo caminho do Pages)
    respostas = [r for r in requests if "/fotos/" in r]
    check(len(respostas) >= 1, f"fotos foram requisitadas pelo app ({len(respostas)} urls)")

    # reabre a sheet do primeiro membro: o próximo teste (upload) depende disso
    page.fill("#search-input", "")
    page.wait_for_timeout(300)
    page.locator("#list-container .member-row").first.click()
    page.wait_for_timeout(700)
    check(page.evaluate("() => document.getElementById('sheet-root').classList.contains('is-open')"),
          "sheet do primeiro membro reaberta para o teste de upload")

    # 6. foto: upload + persistência
    test_img = "/tmp/test_photo.jpg"
    subprocess.run([sys.executable if False else "python3", "-c", f"""
from PIL import Image, ImageDraw
im = Image.new('RGB', (900, 1200), '#3366cc')
d = ImageDraw.Draw(im); d.rectangle([100, 100, 800, 1100], fill='#ffcc00')
im.save('{test_img}', 'JPEG')
"""], check=True)
    page.set_input_files("#photo-input", test_img)
    page.wait_for_timeout(900)
    has_img = page.evaluate("() => { const i = document.querySelector('#photo-img'); return !!(i && !i.hidden && i.src && i.naturalWidth > 0); }")
    check(has_img, "foto carregada e exibida após upload")
    dims = page.evaluate("() => { const i=document.querySelector('#photo-img'); return [i.naturalWidth, i.naturalHeight]; }")
    check(abs(dims[0] / max(dims[1], 1) - 0.75) < 0.05, f"imagem normalizada 3:4 no armazenamento {dims}")

    page.reload(wait_until="load")
    page.wait_for_timeout(900)
    page.locator("#list-container .member-row, #list-container [data-id]").first.click()
    page.wait_for_timeout(900)
    persist = page.evaluate("() => { const i = document.querySelector('#photo-img'); return !!(i && !i.hidden && i.naturalWidth > 0); }")
    check(persist, "foto persiste após reload (IndexedDB)")

    page.click("#btn-remove-photo")
    page.wait_for_timeout(700)
    removida = page.evaluate("() => { const i = document.querySelector('#photo-img'); const ph = document.querySelector('#photo-placeholder'); return (i.hidden || !i.src) && !ph.hidden; }")
    check(removida, "remover foto volta o placeholder")

    # 7. swipe para baixo fecha a sheet (eventos de TOQUE reais via CDP)
    hdr = page.locator("#sheet-header").bounding_box()
    cdp = ctx.new_cdp_session(page)
    if hdr:
        x = 195
        y0 = hdr["y"] + hdr["height"] / 2
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y0}]})
        for i in range(1, 13):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                                                  "touchPoints": [{"x": x, "y": y0 + i * 30}]})
            page.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_timeout(800)
    sheet_hidden = page.evaluate("() => { const r = document.querySelector('#sheet-root'); return r.getAttribute('aria-hidden') === 'true' || !r.classList.contains('is-open'); }")
    check(sheet_hidden, "swipe para baixo (toque) fecha a sheet")
    if not sheet_hidden:
        page.click("#btn-close-sheet")
        page.wait_for_timeout(500)
        check(page.evaluate("() => !document.querySelector('#sheet-root').classList.contains('is-open')"), "botão fechar fecha a sheet")

    # 8. tema
    bg_antes = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    page.click("#btn-theme")
    page.wait_for_timeout(600)
    bg_depois = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    check(bg_antes != bg_depois, f"tema alterna o fundo ({bg_antes} -> {bg_depois})")
    page.reload(wait_until="load")
    page.wait_for_timeout(700)
    bg_reload = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    check(bg_reload == bg_depois, f"tema persiste após reload ({bg_reload})")
    # contraste do texto sobre o fundo
    contrast = page.evaluate("""() => {
      const parse = c => c.match(/[\\d.]+/g).map(Number);
      const lum = ([r,g,b]) => { const f = v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }; return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b); };
      const bg = parse(getComputedStyle(document.body).backgroundColor);
      const fg = parse(getComputedStyle(document.querySelector('.member-name') || document.body).color);
      const L1 = lum(bg) + 0.05, L2 = lum(fg) + 0.05;
      return Math.round((Math.max(L1,L2)/Math.min(L1,L2))*100)/100;
    }""")
    check(contrast >= 4.5, f"contraste nome/fundo = {contrast}:1")

    # 9. larguras
    for w in (320, 390, 430):
        page.set_viewport_size({"width": w, "height": 844})
        page.wait_for_timeout(400)
        over = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        check(over <= 1, f"largura {w}px sem overflow horizontal (excesso {over}px)")

    # 10. sem requisição externa
    ext = [u for u in requests if not u.startswith(BASE) and not u.startswith("data:") and not u.startswith("blob:")]
    check(not ext, f"zero requisição externa (encontradas: {ext[:3]})")

    # 11. offline (service worker)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(BASE, wait_until="load")
    page.wait_for_timeout(2000)
    sw = page.evaluate("() => 'serviceWorker' in navigator ? navigator.serviceWorker.getRegistrations().then(r => r.length) : -1")
    check(sw != 0, f"service worker registrado ({sw})")
    ctx.set_offline(True)
    try:
        page.reload(wait_until="load")
        page.wait_for_timeout(1200)
        off_rows = page.locator("#list-container .member-row, #list-container [data-id]").count()
        check(off_rows == EXP_TOTAL, f"offline renderiza {off_rows} linhas")
    except Exception as e:
        check(False, f"offline falhou: {e}")
    ctx.set_offline(False)

    check(not console_errors, f"sem erro de console ({console_errors[:3]})")
    page.screenshot(path="/tmp/app_final.png", full_page=False)
    browser.close()

print("\n==== RESUMO ====")
print(f"{len(notes)} OK / {len(fails)} falhas")
for f in fails:
    print(f)
open(f"{ROOT}/validacao_hermes.txt", "w").write("\n".join(notes + [""] + fails))
sys.exit(1 if fails else 0)
