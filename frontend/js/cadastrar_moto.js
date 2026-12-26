(() => {
    const {
        requisicao: chamarApi,
        mensagemErro: formatarErro,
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

    const form = document.getElementById("form-moto");
    const botao = document.getElementById("btn-moto");
    const mensagem = document.getElementById("mensagem-moto");

    const campoMarca = document.getElementById("marca");
    const campoModelo = document.getElementById("modelo");
    const campoAno = document.getElementById("ano");
    const campoQuilometragem = document.getElementById("quilometragem");
    const campoConsumo = document.getElementById("consumo");

    campoAno.value = new Date().getFullYear();

    function limparMensagem() {
        mensagem.textContent = "";
        mensagem.classList.remove("status--erro");
    }

    function definirEstadoBotao(carregando) {
        botao.disabled = carregando;
        botao.textContent = carregando
            ? "CADASTRANDO..."
            : "CADASTRAR MOTO";
    }

    function mostrarErro(texto) {
        mensagem.textContent = texto;
        mensagem.classList.add("status--erro");
    }

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        limparMensagem();

        const marca = campoMarca.value.trim();
        const modelo = campoModelo.value.trim();
        const consumo = Number(campoConsumo.value);

        if (!marca) {
            mostrarErro("Informe a marca da moto.");
            campoMarca.focus();
            return;
        }

        if (!modelo) {
            mostrarErro("Informe o modelo da moto.");
            campoModelo.focus();
            return;
        }

        if (!Number.isFinite(consumo) || consumo <= 0) {
            mostrarErro("Informe um consumo médio maior que zero.");
            campoConsumo.focus();
            return;
        }

        definirEstadoBotao(true);

        const dadosMoto = {
            marca,
            modelo,
            ano: Number(campoAno.value),
            quilometragem: Number(campoQuilometragem.value),
            consumo
        };

        try {
            await chamarApi("/moto/create", {
                method: "POST",
                body: JSON.stringify(dadosMoto)
            });

            mensagem.textContent =
                "Moto cadastrada com sucesso. Redirecionando...";

            setTimeout(() => {
                window.location.assign("minha-moto.html");
            }, 900);
        } catch (erro) {
            mostrarErro(formatarErro(erro));
            definirEstadoBotao(false);
        }
    });
})();
