(() => {
    const FALLBACK_LOCAL_API_URL = "http://127.0.0.1:8000";
    const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]", "::1"]);

    const normalizarBaseUrl = (valor) => String(valor || "").trim().replace(/\/+$/, "");

    const lerMetaApiUrl = () => {
        if (typeof document === "undefined") {
            return "";
        }
        const meta = document.querySelector('meta[name="app-api-base-url"]');
        return meta ? String(meta.getAttribute("content") || "").trim() : "";
    };

    const configurada = normalizarBaseUrl(window.APP_API_BASE_URL || lerMetaApiUrl());
    const hostname = typeof window !== "undefined" && window.location
        ? String(window.location.hostname || "").toLowerCase()
        : "";
    const ehAmbienteLocal = LOCAL_HOSTS.has(hostname);

    if (!configurada) {
        if (ehAmbienteLocal) {
            window.APP_API_BASE_URL = FALLBACK_LOCAL_API_URL;
            return;
        }
        throw new Error(
            "APP_API_BASE_URL não configurada para produção. Defina window.APP_API_BASE_URL ou <meta name=\"app-api-base-url\" content=\"https://...\">."
        );
    }

    let urlValida;
    try {
        urlValida = new URL(configurada);
    } catch {
        throw new Error(`APP_API_BASE_URL inválida: "${configurada}".`);
    }

    if (!ehAmbienteLocal && urlValida.protocol !== "https:") {
        throw new Error(
            `APP_API_BASE_URL em produção exige protocolo https: (recebido "${urlValida.protocol}").`
        );
    }

    if (ehAmbienteLocal && urlValida.protocol !== "http:" && urlValida.protocol !== "https:") {
        throw new Error(
            `APP_API_BASE_URL inválida: protocolo "${urlValida.protocol}" não suportado.`
        );
    }

    window.APP_API_BASE_URL = configurada;
})();
