(() => {
    const {
        requisicao: chamarApi,
        mensagemErro: formatarErro,
        formatarData,
        moeda: formatarMoeda,
        numero: formatarNumero,
        dataLocalHoje,
        exigirAutenticacao,
        logout
    } = window.MotoboyApi;

    if (!exigirAutenticacao()) {
        return;
    }

    const btnLogout = document.getElementById("btn-logout");
    if (btnLogout) {
        btnLogout.addEventListener("click", logout);
    }

    const mensagem = document.getElementById("mensagem-dashboard");
    const listaGastos = document.getElementById("lista-gastos-recentes");
    const resumoDia = document.querySelector(".resumo-dia");
    const barraProgresso = document.querySelector(".barra-de-progresso");
    const preenchimentoBarra = document.querySelector(".barra-de-progresso .preenchido");

    function obterIniciais(nome) {
        const partes = String(nome || "")
            .trim()
            .split(/\s+/)
            .filter(Boolean);

        if (!partes.length) {
            return "--";
        }

        return partes
            .slice(0, 2)
            .map((parte) => parte[0].toUpperCase())
            .join("");
    }

    function atualizarUsuario(usuario) {
        const nomeCompleto = usuario && typeof usuario.nome === "string"
            ? usuario.nome.trim()
            : "";

        if (!nomeCompleto) {
            return;
        }

        const perfilNome = document.getElementById("perfil-nome");
        const perfilAvatar = document.getElementById("perfil-avatar");
        const saudacao = document.getElementById("saudacao-usuario");

        if (perfilNome) {
            perfilNome.textContent = nomeCompleto;
        }

        if (perfilAvatar) {
            perfilAvatar.textContent = obterIniciais(nomeCompleto);
        }

        if (saudacao) {
            const primeiroNome = nomeCompleto.split(/\s+/)[0];
            const emoji = document.createElement("span");
            emoji.setAttribute("aria-hidden", "true");
            emoji.textContent = "👋";
            saudacao.replaceChildren(`Olá, ${primeiroNome} `, emoji);
        }
    }

    function atualizarProgressoKm(dados) {
        if (!barraProgresso || !preenchimentoBarra) {
            return;
        }

        const metaKm = Number(dados.meta_km);
        const kmRodados = Math.max(0, Number(dados.km_rodados) || 0);
        const percentual = Number.isFinite(metaKm) && metaKm > 0
            ? Math.min(100, Math.round((kmRodados / metaKm) * 100))
            : 0;

        barraProgresso.setAttribute("aria-valuenow", String(percentual));
        preenchimentoBarra.style.width = `${percentual}%`;
    }

    function renderizarGastosRecentes(abastecimentos, manutencoes) {
        const listaAbastecimentos = Array.isArray(abastecimentos) ? abastecimentos : [];
        const listaManutencoes = Array.isArray(manutencoes) ? manutencoes : [];

        const gastos = [
            ...listaAbastecimentos.map((item) => ({
                titulo: "Abastecimento",
                data: item.data_abastecimento,
                valor: item.valor
            })),
            ...listaManutencoes.map((item) => ({
                titulo: item.tipo || "Manutenção",
                data: item.data_manutencao,
                valor: item.valor
            }))
        ]
            .sort((a, b) => String(b.data || "").localeCompare(String(a.data || "")))
            .slice(0, 3);

        listaGastos.replaceChildren();
        if (!gastos.length) {
            const vazio = document.createElement("p");
            vazio.className = "status";
            vazio.textContent = "Nenhum gasto registrado.";
            listaGastos.append(vazio);
            return;
        }

        gastos.forEach((item) => {
            const linha = document.createElement("article");
            linha.className = "lista-item";

            const detalhes = document.createElement("div");
            const titulo = document.createElement("strong");
            titulo.textContent = item.titulo;
            const data = document.createElement("small");
            data.textContent = formatarData(item.data);

            const valor = document.createElement("strong");
            valor.className = "valor";
            valor.textContent = formatarMoeda(item.valor);

            detalhes.append(titulo, data);
            linha.append(detalhes, valor);
            listaGastos.append(linha);
        });
    }

    chamarApi("/Motoboy/me")
        .then(atualizarUsuario)
        .catch(() => {});

    chamarApi(`/dashboard/resumo?data=${encodeURIComponent(dataLocalHoje())}`)
        .then((dados) => {
            document.getElementById("lucro-liquido").textContent =
                formatarMoeda(dados.lucro_liquido);

            document.getElementById("ganhos").textContent =
                formatarMoeda(dados.lucro_bruto);

            const gastoPorKm =
                (Number(dados.gasto_combustivel_km) || 0) +
                (Number(dados.gasto_manutencao_km) || 0);

            document.getElementById("gastos").textContent =
                `${formatarMoeda(gastoPorKm)}/km`;

            document.getElementById("km-rodados").textContent =
                `${formatarNumero(dados.km_rodados)} km`;

            atualizarProgressoKm(dados);
        })
        .catch((erro) => {
            mensagem.textContent = formatarErro(erro);
            mensagem.classList.add("status--erro");
        })
        .finally(() => {
            if (resumoDia) {
                resumoDia.setAttribute("aria-busy", "false");
            }
        });

    Promise.all([
        chamarApi("/abastecimento/list"),
        chamarApi("/manutencao/list")
    ])
        .then(([abastecimentos, manutencoes]) => {
            renderizarGastosRecentes(abastecimentos, manutencoes);
        })
        .catch((erro) => {
            const falha = document.createElement("p");
            falha.className = "status status--erro";
            falha.textContent = formatarErro(erro);
            listaGastos.replaceChildren(falha);
        });
})();
