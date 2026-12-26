const CACHE_NAME = "app-motoboy-shell-v6";

const APP_SHELL = [
    "./",
    "index.html",
    "login.html",
    "cadastro.html",
    "criar-moto.html",
    "registrar.html",
    "gastos.html",
    "relatorio.html",
    "minha-moto.html",
    "offline.html",
    "manifest.webmanifest",
    "css/style.css",
    "config.js",
    "js/app.js",
    "js/login.js",
    "js/cadastro.js",
    "js/dashboard.js",
    "js/minha-moto.js",
    "js/cadastrar_moto.js",
    "js/registro.js",
    "js/gastos.js",
    "js/relatorio.js",
    "img/logo-icon.png",
    "img/pwa-icon.svg",
    "img/pwa-icon-maskable.svg",
    "img/pwa-icon-192.png",
    "img/pwa-icon-512.png"
];

const API_PREFIXES = [
    "/Motoboy/",
    "/moto/",
    "/abastecimento/",
    "/manutencao/",
    "/dia_de_trabalhada/",
    "/dashboard/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/ready"
];

const podeCachear = (response) => Boolean(response && response.ok && response.type === "basic");

self.addEventListener("install", (event) => {
    event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)));
});

self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys().then((keys) => Promise.all(
            keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
        ))
    );
});

self.addEventListener("message", (event) => {
    if (event.data && event.data.type === "SKIP_WAITING") {
        self.skipWaiting();
    }
});

self.addEventListener("fetch", (event) => {
    const { request } = event;
    const url = new URL(request.url);

    if (request.method !== "GET" || url.origin !== self.location.origin) {
        return;
    }

    if (API_PREFIXES.some((prefix) => url.pathname.startsWith(prefix))) {
        return;
    }

    if (request.mode === "navigate") {
        event.respondWith(
            fetch(request)
                .then((response) => {
                    if (podeCachear(response)) {
                        const copy = response.clone();
                        caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
                    }
                    return response;
                })
                .catch(() => caches.match(request).then(
                    (cached) => cached || caches.match("offline.html")
                ))
        );
        return;
    }

    const isCssOuJs =
        request.destination === "style" ||
        request.destination === "script" ||
        url.pathname.endsWith(".css") ||
        url.pathname.endsWith(".js");

    if (isCssOuJs) {
        const atualizacao = fetch(request).then((response) => {
            if (podeCachear(response)) {
                const copy = response.clone();
                caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
            }
            return response;
        });

        event.respondWith(
            caches.match(request).then((cached) => {
                if (cached) {
                    event.waitUntil(atualizacao.catch(() => {}));
                    return cached;
                }
                return atualizacao;
            })
        );
        return;
    }

    event.respondWith(
        caches.match(request).then((cached) => {
            if (cached) {
                return cached;
            }
            return fetch(request).then((response) => {
                if (podeCachear(response)) {
                    const copy = response.clone();
                    caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
                }
                return response;
            });
        })
    );
});
