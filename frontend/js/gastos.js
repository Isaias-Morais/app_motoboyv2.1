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

    const form = document.getElementById("form-gasto");
    const tipo = document.getElementById("tipo");
    const tipoManutencao = document.getElementById("tipo-manutencao");
    const campoPosto = document.getElementById("posto");
    const campoLitros = document.getElementById("litros");
    const campoDescricao = document.getElementById("descricao");
    const campoData = document.getElementById("data");
    const mensagem = document.getElementById("mensagem-gasto");
    const botao = document.getElementById("btn-gasto");
    const lista = document.getElementById("lista-gastos");

    const campos = {
        posto: document.getElementById("campo-posto"),
        litros: document.getElementById("campo-litros"),
        tanque: document.getElementById("campo-tanque"),
        tipoManutencao: document.getElementById("campo-tipo-manutencao"),
        descricao: document.getElementById("campo-descricao")
    };

    function exibirMensagem(texto, erro = false) {
        mensagem.textContent = texto;
        mensagem.classList.toggle("status--erro", erro);
    }

    function atualizarTipo() {
        const abastecimento = tipo.value === "abastecimento";
        campos.posto.classList.toggle("campo--oculto", !abastecimento);
        campos.litros.classList.toggle("campo--oculto", !abastecimento);
        campos.tanque.classList.toggle("campo--oculto", !abastecimento);
        campos.tipoManutencao.classList.toggle("campo--oculto", abastecimento);
        campos.descricao.classList.toggle("campo--oculto", abastecimento);

        campoPosto.required = abastecimento;
        campoLitros.required = abastecimento;
        tipoManutencao.required = !abastecimento;
        campoDescricao.required = !abastecimento;
    }

    function montarDetalhe(item) {
        const dataFormatada = formatarData(item.data);

        if (item.categoria === "abastecimento") {
            const posto = item.posto ? String(item.posto).trim() : "";
            const litros = Number(item.litros);
            const infoLitros = Number.isFinite(litros) && litros > 0
                ? ` (${formatarNumero(litros)} L)`
                : "";

            return posto
                ? `${dataFormatada} • ${posto}${infoLitros}`
                : `${dataFormatada}${infoLitros}`;
        }

        const descricao = item.descricao ? String(item.descricao).trim() : "";
        return descricao ? `${dataFormatada} • ${descricao}` : dataFormatada;
    }

    async function excluirGasto(item, botaoExcluir) {
        const confirmar = window.confirm(
            `Excluir ${item.titulo} de ${formatarMoeda(item.valor)}? Esta ação não pode ser desfeita.`
        );

        if (!confirmar) {
            return;
        }

        botaoExcluir.disabled = true;
        exibirMensagem("");

        const endpoint = item.categoria === "abastecimento"
            ? `/abastecimento/delete?abastecimento_id=${encodeURIComponent(item.id)}`
            : `/manutencao/delete?manutencao_id=${encodeURIComponent(item.id)}`;

        try {
            await chamarApi(endpoint, { method: "DELETE" });
            exibirMensagem("Gasto excluído com sucesso.");
            await carregarGastos();
        } catch (erro) {
            exibirMensagem(formatarErro(erro), true);
            botaoExcluir.disabled = false;
        }
    }

    function renderizarGastos(abastecimentos, manutencoes) {
        const listaAbastecimentos = Array.isArray(abastecimentos) ? abastecimentos : [];
        const listaManutencoes = Array.isArray(manutencoes) ? manutencoes : [];

        const gastos = [
            ...listaAbastecimentos.map((item) => ({
                id: item.id,
                categoria: "abastecimento",
                titulo: "Abastecimento",
                data: item.data_abastecimento,
                valor: item.valor,
                posto: item.posto,
                litros: item.litros
            })),
            ...listaManutencoes.map((item) => ({
                id: item.id,
                categoria: "manutencao",
                titulo: item.tipo || "Manutenção",
                data: item.data_manutencao,
                valor: item.valor,
                descricao: item.descricao
            }))
        ]
            .sort((a, b) => String(b.data || "").localeCompare(String(a.data || "")))
            .slice(0, 6);

        lista.replaceChildren();
        if (!gastos.length) {
            const vazio = document.createElement("p");
            vazio.className = "status";
            vazio.textContent = "Nenhum gasto registrado.";
            lista.append(vazio);
            return;
        }

        gastos.forEach((item) => {
            const linha = document.createElement("article");
            linha.className = "lista-item";

            const detalhes = document.createElement("div");
            const titulo = document.createElement("strong");
            titulo.textContent = item.titulo;
            const info = document.createElement("small");
            info.textContent = montarDetalhe(item);
            detalhes.append(titulo, info);

            const acoes = document.createElement("div");
            acoes.className = "lista-item-acoes";

            const valor = document.createElement("strong");
            valor.className = "valor";
            valor.textContent = formatarMoeda(item.valor);

            const botaoExcluir = document.createElement("button");
            botaoExcluir.className = "button button--danger btn-excluir-gasto";
            botaoExcluir.type = "button";
            botaoExcluir.textContent = "Excluir";
            botaoExcluir.addEventListener("click", () => {
                excluirGasto(item, botaoExcluir);
            });

            acoes.append(valor, botaoExcluir);
            linha.append(detalhes, acoes);
            lista.append(linha);
        });
    }

    async function carregarGastos() {
        const [abastecimentos, manutencoes] = await Promise.all([
            chamarApi("/abastecimento/list"),
            chamarApi("/manutencao/list")
        ]);
        renderizarGastos(abastecimentos, manutencoes);
    }

    tipo.addEventListener("change", atualizarTipo);
    atualizarTipo();
    campoData.value = dataLocalHoje();

    form.addEventListener("submit", async (evento) => {
        evento.preventDefault();

        const abastecimento = tipo.value === "abastecimento";
        const valor = Number(document.getElementById("valor").value);
        const quilometragem = Number(document.getElementById("quilometragem").value);

        exibirMensagem("");

        let corpo;
        if (abastecimento) {
            const posto = campoPosto.value.trim();
            const litros = Number(campoLitros.value);

            if (!posto) {
                exibirMensagem("Informe o nome do posto.", true);
                campoPosto.focus();
                return;
            }

            if (!Number.isFinite(litros) || litros <= 0) {
                exibirMensagem("Informe a quantidade de litros abastecidos.", true);
                campoLitros.focus();
                return;
            }

            corpo = {
                data: campoData.value,
                posto,
                litros,
                valor,
                tanque_completo: document.getElementById("tanque-completo").checked,
                quilometragem_abastecimento: quilometragem
            };
        } else {
            const descricao = campoDescricao.value.trim();
            const tipoSelecionado = tipoManutencao.value || "Manutenção geral";

            if (!descricao) {
                exibirMensagem("Informe a descrição da manutenção.", true);
                campoDescricao.focus();
                return;
            }

            corpo = {
                data_manutencao: campoData.value,
                tipo: tipoSelecionado,
                descricao,
                valor,
                quilometragem_manutencao: quilometragem
            };
        }

        botao.disabled = true;
        botao.textContent = "SALVANDO...";

        try {
            await chamarApi(
                abastecimento ? "/abastecimento/create" : "/manutencao/create",
                {
                    method: "POST",
                    body: JSON.stringify(corpo)
                }
            );

            exibirMensagem("Gasto registrado com sucesso.");
            form.reset();
            tipo.value = abastecimento ? "abastecimento" : "manutencao";
            tipoManutencao.value = "Manutenção geral";
            campoData.value = dataLocalHoje();
            atualizarTipo();
            await carregarGastos();
        } catch (erro) {
            exibirMensagem(formatarErro(erro), true);
        } finally {
            botao.disabled = false;
            botao.textContent = "REGISTRAR GASTO";
        }
    });

    carregarGastos().catch((erro) => {
        const falha = document.createElement("p");
        falha.className = "status status--erro";
        falha.textContent = formatarErro(erro);
        lista.replaceChildren(falha);
    });
})();
