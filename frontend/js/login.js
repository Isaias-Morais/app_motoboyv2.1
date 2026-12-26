(() => {
    const { baseUrl, formatarErroApi, mensagemErro } = window.MotoboyApi;
    const form = document.getElementById("form-login");
    const botao = document.getElementById("btn-login");
    const mensagem = document.getElementById("mensagem-login");
    const campoEmail = document.getElementById("email");
    const campoSenha = document.getElementById("senha");

    function exibirErro(texto) {
        mensagem.textContent = texto;
        mensagem.classList.add("status--erro");
    }

    function limparMensagem() {
        mensagem.textContent = "";
        mensagem.classList.remove("status--erro");
    }

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        const email = campoEmail.value.trim();
        const senha = campoSenha.value;

        if (!email) {
            exibirErro("Informe seu e-mail.");
            return;
        }

        botao.disabled = true;
        botao.textContent = "ENTRANDO...";
        limparMensagem();

        try {
            const dados = new URLSearchParams({
                username: email,
                password: senha,
                grant_type: "password"
            });

            const resposta = await fetch(`${baseUrl}/Motoboy/auth`, {
                method: "POST",
                headers: {
                    Accept: "application/json",
                    "Content-Type": "application/x-www-form-urlencoded"
                },
                body: dados
            });

            const resultado = await resposta.json().catch(() => ({}));
            if (!resposta.ok || !resultado.access_token) {
                throw new Error(formatarErroApi(resultado, "Não foi possível entrar."));
            }

            localStorage.setItem("access_token", resultado.access_token);
            window.location.assign("index.html");
        } catch (erro) {
            exibirErro(mensagemErro(erro));
            botao.disabled = false;
            botao.textContent = "ENTRAR";
        }
    });
})();
