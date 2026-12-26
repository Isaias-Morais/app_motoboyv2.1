(() => {
    const {
        requisicao: chamarApi,
        mensagemErro: formatarErro,
        numero: formatarNumero,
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

    const mensagem = document.getElementById("mensagem-moto");
    const titulo = document.getElementById("moto-titulo");
    const modelo = document.getElementById("moto-modelo");
    const ano = document.getElementById("moto-ano");
    const quilometragem = document.getElementById("moto-km");
    const consumo = document.getElementById("moto-consumo");
    const telaMoto = document.querySelector(".tela-minha-moto");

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

    function atualizarPerfil(usuario) {
        const nomeCompleto = usuario && typeof usuario.nome === "string"
            ? usuario.nome.trim()
            : "";

        if (!nomeCompleto) {
            return;
        }

        const perfilNome = document.getElementById("perfil-nome");
        const perfilAvatar = document.getElementById("perfil-avatar");

        if (perfilNome) {
            perfilNome.textContent = nomeCompleto;
        }

        if (perfilAvatar) {
            perfilAvatar.textContent = obterIniciais(nomeCompleto);
        }
    }

    function exibirMoto(moto) {
        titulo.textContent = `${moto.marca} ${moto.modelo}`;
        modelo.textContent = moto.modelo;
        ano.textContent = moto.ano;
        quilometragem.textContent = `${formatarNumero(moto.quilometragem)} km`;
        consumo.textContent = `${formatarNumero(moto.consumo)} km/L`;
    }

    function exibirErro(erro) {
        const textoErro = formatarErro(erro);

        if (erro && erro.status === 404) {
            const link = document.createElement("a");
            link.href = "criar-moto.html";
            link.textContent = "Cadastrar moto";
            mensagem.replaceChildren(`${textoErro} `, link);
        } else {
            mensagem.textContent = textoErro;
        }

        mensagem.classList.add("status--erro");
    }

    function sincronizarOpcoes(seletor, motos, motoAtivaId, valorSelecionado) {
        seletor.replaceChildren();

        motos.forEach((moto) => {
            const opcao = document.createElement("option");
            opcao.value = String(moto.id);
            const sufixoAtiva = moto.id === motoAtivaId ? " (ativa)" : "";
            opcao.textContent = `${moto.marca} ${moto.modelo} — ${formatarNumero(moto.quilometragem)} km${sufixoAtiva}`;
            opcao.selected = moto.id === valorSelecionado;
            seletor.append(opcao);
        });
    }

    function criarSeletorMoto(motos, motoAtiva) {
        if (!Array.isArray(motos) || motos.length < 2) {
            return;
        }

        let motoAtivaAtual = motoAtiva;

        const secao = document.createElement("section");
        secao.className = "card";

        const cabecalho = document.createElement("h2");
        cabecalho.textContent = "Trocar moto ativa";

        const campo = document.createElement("div");
        campo.className = "campo";

        const label = document.createElement("label");
        label.htmlFor = "moto-ativa";
        label.textContent = "Moto usada nos próximos registros";

        const seletor = document.createElement("select");
        seletor.id = "moto-ativa";

        campo.append(label, seletor);

        const acoes = document.createElement("div");
        acoes.className = "acoes-moto";

        const botao = document.createElement("button");
        botao.className = "button";
        botao.id = "btn-trocar-moto";
        botao.type = "button";
        botao.textContent = "ATIVAR MOTO";

        const botaoExcluir = document.createElement("button");
        botaoExcluir.className = "button button--danger";
        botaoExcluir.id = "btn-excluir-moto";
        botaoExcluir.type = "button";
        botaoExcluir.textContent = "EXCLUIR MOTO SELECIONADA";

        acoes.append(botao, botaoExcluir);

        const status = document.createElement("p");
        status.className = "status";
        status.id = "mensagem-moto-ativa";
        status.setAttribute("role", "status");
        status.setAttribute("aria-live", "polite");

        secao.append(cabecalho, campo, acoes, status);

        sincronizarOpcoes(seletor, motos, motoAtivaAtual.id, motoAtivaAtual.id);

        botao.addEventListener("click", async () => {
            const motoId = Number(seletor.value);
            botao.disabled = true;
            status.textContent = "";
            status.classList.remove("status--erro");

            try {
                await chamarApi(`/Motoboy/ativa/moto?moto_id=${encodeURIComponent(motoId)}`, {
                    method: "PATCH"
                });

                const motoSelecionada = motos.find((moto) => moto.id === motoId);
                if (motoSelecionada) {
                    motoAtivaAtual = motoSelecionada;
                    exibirMoto(motoAtivaAtual);
                    sincronizarOpcoes(seletor, motos, motoAtivaAtual.id, motoAtivaAtual.id);
                }

                status.textContent = "Moto ativa alterada com sucesso.";
            } catch (erro) {
                status.textContent = formatarErro(erro);
                status.classList.add("status--erro");
            } finally {
                botao.disabled = false;
            }
        });

        botaoExcluir.addEventListener("click", async () => {
            const motoId = Number(seletor.value);

            if (motoId === motoAtivaAtual.id) {
                status.textContent = "Ative outra moto antes de excluir a moto ativa.";
                status.classList.add("status--erro");
                return;
            }

            const motoSelecionada = motos.find((moto) => moto.id === motoId);
            if (!motoSelecionada) {
                status.textContent = "Não foi possível localizar a moto selecionada.";
                status.classList.add("status--erro");
                return;
            }

            const confirmar = window.confirm(
                `Excluir ${motoSelecionada.marca} ${motoSelecionada.modelo}? Esta ação não pode ser desfeita.`
            );

            if (!confirmar) {
                return;
            }

            botaoExcluir.disabled = true;
            status.textContent = "";
            status.classList.remove("status--erro");

            try {
                await chamarApi(`/moto/delete?moto_id=${encodeURIComponent(motoId)}`, {
                    method: "DELETE"
                });
                window.location.reload();
            } catch (erro) {
                status.textContent = formatarErro(erro);
                status.classList.add("status--erro");
                botaoExcluir.disabled = false;
            }
        });

        telaMoto.append(secao);
    }

    async function carregarPagina() {
        const [motoAtiva, motos] = await Promise.all([
            chamarApi("/Motoboy/busca/moto"),
            chamarApi("/moto/motos")
        ]);

        exibirMoto(motoAtiva);
        criarSeletorMoto(motos, motoAtiva);
    }

    chamarApi("/Motoboy/me")
        .then(atualizarPerfil)
        .catch(() => {});

    carregarPagina().catch(exibirErro);
})();
