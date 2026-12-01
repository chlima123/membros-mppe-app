/* Service worker — Membros MPPE
   Navegação: network-first (um deploy novo aparece na primeira abertura online).
   Assets: cache-first. Offline: serve o último index.html em cache + fotos precacheadas. */
const CACHE_NAME = 'membros-v19';
const BASE_ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-180.png',
  './icon-512.png'
];
// Fotos do acervo: lista gerada por build.py a partir do campo `foto` do dataset.
const FOTOS = [
  "./fotos/alexandre-guilherme-pino-da-silva-filho.jpg",
  "./fotos/ana-clezia-ferreira-nunes.jpg",
  "./fotos/ana-joemia-marques-da-rocha.jpg",
  "./fotos/ana-maria-moura-maranhao-da-fonte.jpg",
  "./fotos/ana-rita-coelho-colaco-dias.jpg",
  "./fotos/andre-angelo-de-almeida.jpg",
  "./fotos/andre-jacinto-de-almeida-neto.jpg",
  "./fotos/andreia-aparecida-moura-de-couto.jpg",
  "./fotos/ariano-tercio-silva-de-aguiar.jpg",
  "./fotos/augusto-cesar-vasconcelos-galvao.jpg",
  "./fotos/bruna-de-macedo-breda.jpg",
  "./fotos/bruno-luiz-porcino-goncalves-pereira.jpg",
  "./fotos/bruno-santacatharina-carvalho-de-lima.jpg",
  "./fotos/camila-mendes-de-santana-coutinho.jpg",
  "./fotos/camila-veiga-chetto-coutinho.jpg",
  "./fotos/carlos-henrique-freitas-dos-santos.jpg",
  "./fotos/carolina-gurgel-lima.jpg",
  "./fotos/crisley-patrick-tostes.jpg",
  "./fotos/daniel-jose-mesquita-monteiro-dias.jpg",
  "./fotos/denis-renato-dos-santos-cruz.jpg",
  "./fotos/diogenes-luciano-nogueira-moreira.jpg",
  "./fotos/domingos-de-araujo-bessa-neto.jpg",
  "./fotos/eduardo-leal-dos-santos.jpg",
  "./fotos/eduardo-pimentel-de-vasconcelos-de-aquino.jpg",
  "./fotos/eryne-avila-dos-anjos-luna.jpg",
  "./fotos/fabio-de-sousa-castro.jpg",
  "./fotos/fabio-henrique-cavalcanti-estevam.jpg",
  "./fotos/felipe-de-almeida-cardoso.jpg",
  "./fotos/fernando-henrique-ferreira-cunha-ramos.jpg",
  "./fotos/filipe-coutinho-lima-britto.jpg",
  "./fotos/flavio-augusto-godoy.jpg",
  "./fotos/francisco-heriberto-araujo-pereira-neto.jpg",
  "./fotos/gabriela-lima-lapenda-figueiroa.jpg",
  "./fotos/gabriela-tavares-almeida.jpg",
  "./fotos/guilherme-graciliano-araujo-lima.jpg",
  "./fotos/gustavo-adriao-gomes-da-silva-franca.jpg",
  "./fotos/gustavo-henrique-holanda-dias-kershaw.jpg",
  "./fotos/hilen-correia-santos.jpg",
  "./fotos/ilanna-diniz-martins.jpg",
  "./fotos/iron-miranda-dos-anjos.jpg",
  "./fotos/izabella-alves-de-souza.jpg",
  "./fotos/jessica-louise-bezerra-varela.jpg",
  "./fotos/jessica-neves-de-almeida-morais.jpg",
  "./fotos/joao-marcos-conserva-feitoza.jpg",
  "./fotos/joao-paulo-carvalho-dos-santos.jpg",
  "./fotos/larissa-de-almeida-moura-albuquerque.jpg",
  "./fotos/leandro-guedes-matos.jpg",
  "./fotos/leandro-leitao-noronha.jpg",
  "./fotos/licio-paes-rodrigues-filho.jpg",
  "./fotos/marcel-gustavo-correa.jpg",
  "./fotos/maria-cecilia-soares-tertuliano.jpg",
  "./fotos/mario-henrique-dalmeida-ferreira.jpg",
  "./fotos/mateus-de-souza-alves-cavalcanti.jpg",
  "./fotos/milena-de-oliveira-santos-do-carmo.jpg",
  "./fotos/nycole-sofia-teixeira-rego.jpg",
  "./fotos/ozenilda-da-conceicao-neves.jpg",
  "./fotos/pamela-guimaraes-rocha.jpg",
  "./fotos/patricia-ferreira-wanderley-de-siqueira-golding.jpg",
  "./fotos/rafael-moreira-steinberger.jpg",
  "./fotos/regina-wanderley-leite-de-almeida.jpg",
  "./fotos/renata-de-lima-landim.jpg",
  "./fotos/roane-melo-bezerra.jpg",
  "./fotos/rodrigo-amorim-da-silva-santos.jpg",
  "./fotos/romulo-siqueira-franca.jpg",
  "./fotos/roosevelt-oliveira-de-melo-neto.jpg",
  "./fotos/sofia-medes-bezerra-de-carvalho.jpg",
  "./fotos/tamara-lopes-de-moraes-chezzi.jpg",
  "./fotos/themes-jaciara-mergulhao-da-costa.jpg",
  "./fotos/tiago-sales-boulhosa-gonzalez.jpg",
  "./fotos/victor-fernando-santos-de-brito.jpg",
  "./fotos/vinicius-costa-e-silva.jpg",
  "./fotos/vinicius-silva-de-araujo.jpg",
  "./fotos/vinicius-valentim-almeida.jpg",
  "./fotos/wanessa-kelly-almeida-silva.jpg",
];
const ASSETS = BASE_ASSETS.concat(FOTOS);

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;   // wa.me e afins passam direto

  const isNavigation =
    req.mode === 'navigate' ||
    url.pathname.endsWith('/') ||
    url.pathname.endsWith('index.html');

  if (isNavigation) {
    event.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put('./index.html', copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match('./index.html').then((c) => c || caches.match('./')))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      if (cached) return cached;
      return fetch(req).then((res) => {
        if (res && res.status === 200 && res.type === 'basic') {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      });
    })
  );
});
