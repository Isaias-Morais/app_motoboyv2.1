(() => {
    const API_BASE_URL = window.APP_API_BASE_URL || "http://127.0.0.1:8000";
    const TOKEN_KEY = "access_token";

    const NOMES_CAMPOS_API = {
        nome: "Nome",
        email: "E-mail",
        idade: "Idade",
        senha: "Senha",
        senha_nova: "Nova senha",
        marca: "Marca",
        modelo: "Modelo",
        ano: "Ano",
        quilometragem: "Quilometragem",
        consumo: "Consumo",
        valor: "Valor",
        posto: "Posto",
        litros: "Litros",
        tipo: "Tipo",
        descricao: "Descrição",
        ganho_bruto: "Ganho bruto",
        quilometragem_inicial: "Quilometragem inicial",
        quilometragem_final: "Quilometragem final",
        data_trabalhada: "Data trabalhada",
        data_manutencao: "Data da manutenção",
        data: "Data",
        quilometragem_abastecimento: "Quilometragem do abastecimento",
        quilometragem_manutencao: "Quilometragem da manutenção"
    };

    if ("serviceWorker" in navigator) {
        window.addEventListener("load", () => {
            navigator.serviceWorker.register("service-worker.js").catch((erro) => {
                console.warn("Não foi possível registrar o Service Worker:", erro);
            });
        });
    }

    const tokenSalvo = () => localStorage.getItem(TOKEN_KEY);

    const limparSessao = () => {
        localStorage.removeItem(TOKEN_KEY);
    };

    const logout = () => {
        limparSessao();
        window.location.assign("login.html");
    };

    const exigirAutenticacao = () => {
        if (!tokenSalvo()) {
            window.location.assign("login.html");
            return false;
        }
        return true;
    };

    const extrairCampoErro = (loc) => {
        if (!Array.isArray(loc)) {
            return "";
        }
        const partes = loc.filter(
            (parte) => parte !== "body" && parte !== "query" && parte !== "path"
        );
        if (partes.length === 0) {
            return "";
        }
        const ultimo = partes[partes.length - 1];
        if (typeof ultimo === "string") {
            return NOMES_CAMPOS_API[ultimo] || ultimo.replace(/_/g, " ");
        }
        return String(ultimo);
    };

    const traduzirMensagemValidacao = (item) => {
        const tipo = item && typeof item.type === "string" ? item.type : "";
        const ctx = item && item.ctx && typeof item.ctx === "object" ? item.ctx : {};
        const msgBruta = item && typeof item.msg === "string" ? item.msg.trim() : "";
        const msg = msgBruta.replace(/^Value error,\s*/i, "");

        if (tipo === "missing" || /^Field required$/i.test(msg)) {
            return "campo obrigatório";
        }
        if (tipo === "string_too_short" && ctx.min_length !== undefined) {
            return `deve ter pelo menos ${ctx.min_length} caracteres`;
        }
        if (tipo === "string_too_long" && ctx.max_length !== undefined) {
            return `deve ter no máximo ${ctx.max_length} caracteres`;
        }
        if (tipo === "greater_than_equal" && ctx.ge !== undefined) {
            return `deve ser maior ou igual a ${ctx.ge}`;
        }
        if (tipo === "greater_than" && ctx.gt !== undefined) {
            return `deve ser maior que ${ctx.gt}`;
        }
        if (tipo === "less_than_equal" && ctx.le !== undefined) {
            return `deve ser menor ou igual a ${ctx.le}`;
        }
        if (tipo === "less_than" && ctx.lt !== undefined) {
            return `deve ser menor que ${ctx.lt}`;
        }
        if (tipo === "int_parsing") {
            return "deve ser um número inteiro";
        }
        if (tipo === "float_parsing" || tipo === "decimal_parsing") {
            return "deve ser um número válido";
        }
        if (tipo === "date_parsing" || tipo === "date_from_datetime_parsing") {
            return "data inválida";
        }
        if (/not a valid email address/i.test(msg)) {
            return "e-mail inválido";
        }
        return msg || "valor inválido";
    };

    const formatarErroApi = (dados, padrao = "Não foi possível concluir a operação.") => {
        if (dados && typeof dados.detail === "string" && dados.detail.trim()) {
            return dados.detail.trim();
        }
        if (dados && Array.isArray(dados.detail) && dados.detail.length > 0) {
            const mensagens = dados.detail
                .map((item) => {
                    if (typeof item === "string") {
                        return item.trim();
                    }
                    const campo = extrairCampoErro(item && item.loc);
                    const msg = traduzirMensagemValidacao(item);
                    return campo ? `${campo}: ${msg}` : msg;
                })
                .filter(Boolean);
            if (mensagens.length > 0) {
                return mensagens.join("; ");
            }
        }
        return padrao;
    };

    const dataLocalHoje = (referencia = new Date()) => {
        const ano = referencia.getFullYear();
        const mes = String(referencia.getMonth() + 1).padStart(2, "0");
        const dia = String(referencia.getDate()).padStart(2, "0");
        return `${ano}-${mes}-${dia}`;
    };

    const formatarData = (valor) => {
        if (valor === null || valor === undefined || valor === "") {
            return "—";
        }
        let data;
        if (typeof valor === "string") {
            const texto = valor.trim();
            if (!texto) {
                return "—";
            }
            data = /^\d{4}-\d{2}-\d{2}$/.test(texto)
                ? new Date(`${texto}T00:00:00`)
                : new Date(texto);
        } else if (valor instanceof Date) {
            data = valor;
        } else {
            data = new Date(valor);
        }

        if (Number.isNaN(data.getTime())) {
            return "—";
        }
        return new Intl.DateTimeFormat("pt-BR").format(data);
    };

    const mensagemErro = (erro) => {
        if (erro instanceof TypeError) {
            return "Não foi possível conectar à API. Confira sua conexão.";
        }
        return erro && erro.message ? erro.message : "Não foi possível concluir a operação.";
    };

    async function requisicao(caminho, opcoes = {}) {
        const token = tokenSalvo();
        if (!token) {
            limparSessao();
            window.location.assign("login.html");
            throw Object.assign(new Error("Você precisa entrar na sua conta primeiro."), {
                status: 401
            });
        }

        const resposta = await fetch(API_BASE_URL + caminho, {
            ...opcoes,
            headers: {
                Authorization: "Bearer " + token,
                Accept: "application/json",
                ...(opcoes.body ? { "Content-Type": "application/json" } : {}),
                ...opcoes.headers
            }
        });

        const dados = await resposta.json().catch(() => ({}));
        if (!resposta.ok) {
            if (resposta.status === 401) {
                limparSessao();
                window.location.assign("login.html");
                throw Object.assign(new Error("Sua sessão expirou. Entre novamente."), {
                    status: 401
                });
            }
            throw Object.assign(new Error(formatarErroApi(dados)), {
                status: resposta.status
            });
        }
        return dados;
    }

    const moeda = (valor) => new Intl.NumberFormat("pt-BR", {
        style: "currency",
        currency: "BRL"
    }).format(Number(valor) || 0);

    const numero = (valor) => new Intl.NumberFormat("pt-BR", {
        maximumFractionDigits: 1
    }).format(Number(valor) || 0);

    window.MotoboyApi = {
        baseUrl: API_BASE_URL,
        tokenSalvo,
        limparSessao,
        logout,
        exigirAutenticacao,
        requisicao,
        formatarErroApi,
        mensagemErro,
        formatarData,
        dataLocalHoje,
        moeda,
        numero
    };
})();
