import pytest
from fastapi.testclient import TestClient

from backend.tests.conftest import criar_moto, criar_usuario_e_headers


@pytest.mark.parametrize(
    "payload",
    [
        {"marca": "Honda", "modelo": "CG", "ano": 1899, "quilometragem": 0, "consumo": 30},
        {"marca": "Honda", "modelo": "CG", "ano": 2101, "quilometragem": 0, "consumo": 30},
        {"marca": "   ", "modelo": "CG", "ano": 2024, "quilometragem": 0, "consumo": 30},
        {"marca": "Honda", "modelo": "", "ano": 2024, "quilometragem": 0, "consumo": 30},
        {"marca": "Honda", "modelo": "CG", "ano": 2024, "quilometragem": -1, "consumo": 30},
        {"marca": "Honda", "modelo": "CG", "ano": 2024, "quilometragem": 0, "consumo": -5},
    ],
)
def test_validacao_pydantic_moto(client: TestClient, payload: dict):
    _, headers, _ = criar_usuario_e_headers(client, email="val-moto@teste.com")
    resp = client.post("/moto/create", headers=headers, json=payload)
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {
            "data": "2026-03-10",
            "posto": "Posto X",
            "litros": 0,
            "valor": 50,
            "quilometragem_abastecimento": 10000,
        },
        {
            "data": "2026-03-10",
            "posto": "Posto X",
            "litros": -2,
            "valor": 50,
            "quilometragem_abastecimento": 10000,
        },
        {
            "data": "2026-03-10",
            "posto": "Posto X",
            "litros": 5,
            "valor": 0,
            "quilometragem_abastecimento": 10000,
        },
        {
            "data": "2026-03-10",
            "posto": "   ",
            "litros": 5,
            "valor": 50,
            "quilometragem_abastecimento": 10000,
        },
    ],
)
def test_validacao_pydantic_abastecimento(client: TestClient, payload: dict):
    _, headers, _ = criar_usuario_e_headers(client, email="val-abast@teste.com")
    criar_moto(client, headers)
    resp = client.post("/abastecimento/create", headers=headers, json=payload)
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {
            "data_manutencao": "2026-03-10",
            "tipo": "Freios",
            "descricao": "Pastilha",
            "valor": 0,
            "quilometragem_manutencao": 10000,
        },
        {
            "data_manutencao": "2026-03-10",
            "tipo": "Freios",
            "descricao": "Pastilha",
            "valor": -10,
            "quilometragem_manutencao": 10000,
        },
        {
            "data_manutencao": "2026-03-10",
            "tipo": "   ",
            "descricao": "Pastilha",
            "valor": 50,
            "quilometragem_manutencao": 10000,
        },
    ],
)
def test_validacao_pydantic_manutencao(client: TestClient, payload: dict):
    _, headers, _ = criar_usuario_e_headers(client, email="val-manut@teste.com")
    criar_moto(client, headers)
    resp = client.post("/manutencao/create", headers=headers, json=payload)
    assert resp.status_code == 422


def test_validacao_dia_de_trabalho_e_null_explicito_no_update(client: TestClient):
    _, headers, _ = criar_usuario_e_headers(client, email="val-dia@teste.com")
    criar_moto(client, headers, quilometragem=10000)

    resp_ganho_neg = client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-10",
            "quilometragem_inicial": 10000,
            "quilometragem_final": 10100,
            "ganho_bruto": -1,
        },
    )
    assert resp_ganho_neg.status_code == 422

    resp_km_inv = client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-10",
            "quilometragem_inicial": 10100,
            "quilometragem_final": 10050,
            "ganho_bruto": 100,
        },
    )
    assert resp_km_inv.status_code == 400

    dia_criado = client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-10",
            "quilometragem_inicial": 10000,
            "quilometragem_final": 10100,
            "ganho_bruto": 150,
        },
    )
    assert dia_criado.status_code == 200
    dia_id = dia_criado.json()["id"]

    for payload_nulo in (
        {"ganho_bruto": None},
        {"quilometragem_inicial": None},
        {"quilometragem_final": None},
    ):
        resp_null = client.patch(
            f"/dia_de_trabalhada/update?id={dia_id}",
            headers=headers,
            json=payload_nulo,
        )
        assert resp_null.status_code == 422


def test_regras_hodometro_retroativo_mesma_data_update_e_delete(client: TestClient):
    _, headers, _ = criar_usuario_e_headers(client, email="odo@teste.com")
    moto = criar_moto(client, headers, quilometragem=10000)

    # Dia 1: 10000 -> 10100
    d1 = client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-01",
            "quilometragem_inicial": 10000,
            "quilometragem_final": 10100,
            "ganho_bruto": 200,
        },
    )
    assert d1.status_code == 200

    # Dia 3: 10200 -> 10300 (hodômetro da moto sobe para 10300)
    d3 = client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-03",
            "quilometragem_inicial": 10200,
            "quilometragem_final": 10300,
            "ganho_bruto": 250,
        },
    )
    assert d3.status_code == 200
    d3_id = d3.json()["id"]
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10300

    # Retroativo no Dia 2 inválido: menor que Dia 1 (10100)
    assert (
        client.post(
            "/abastecimento/create",
            headers=headers,
            json={
                "data": "2026-03-02",
                "posto": "Posto Retro",
                "litros": 5,
                "valor": 30,
                "quilometragem_abastecimento": 10090,
            },
        ).status_code
        == 400
    )

    # Retroativo no Dia 2 inválido: maior que km_inicial do Dia 3 (10200)
    assert (
        client.post(
            "/manutencao/create",
            headers=headers,
            json={
                "data_manutencao": "2026-03-02",
                "tipo": "Revisão",
                "descricao": "Teste",
                "valor": 50,
                "quilometragem_manutencao": 10210,
            },
        ).status_code
        == 400
    )

    # Retroativo válido no Dia 2 (entre 10100 e 10200) não reduz hodômetro atual (10300)
    abast_retro = client.post(
        "/abastecimento/create",
        headers=headers,
        json={
            "data": "2026-03-02",
            "posto": "Posto Retro OK",
            "litros": 5,
            "valor": 30,
            "quilometragem_abastecimento": 10150,
        },
    )
    assert abast_retro.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10300

    # Mesma data do Dia 3: km < km_inicial (10200) -> 400
    assert (
        client.post(
            "/manutencao/create",
            headers=headers,
            json={
                "data_manutencao": "2026-03-03",
                "tipo": "Freios",
                "descricao": "Ajuste",
                "valor": 20,
                "quilometragem_manutencao": 10190,
            },
        ).status_code
        == 400
    )

    # Mesma data do Dia 3: km >= km_inicial (10250) -> 200
    manut_mesma_data = client.post(
        "/manutencao/create",
        headers=headers,
        json={
            "data_manutencao": "2026-03-03",
            "tipo": "Freios",
            "descricao": "Ajuste",
            "valor": 20,
            "quilometragem_manutencao": 10250,
        },
    )
    assert manut_mesma_data.status_code == 200
    manut_id = manut_mesma_data.json()["id"]

    # Update do Dia 3 recalcula quilometragem da moto (sobe para 10350 e depois cai para 10280)
    upd_sobe = client.patch(
        f"/dia_de_trabalhada/update?id={d3_id}",
        headers=headers,
        json={"quilometragem_final": 10350},
    )
    assert upd_sobe.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10350

    upd_desce = client.patch(
        f"/dia_de_trabalhada/update?id={d3_id}",
        headers=headers,
        json={"quilometragem_final": 10280},
    )
    assert upd_desce.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10280

    # Delete do Dia 3 recalcula hodômetro para o próximo maior registro (manutenção 10250)
    del_d3 = client.delete("/dia_de_trabalhada/delete?dia_date=2026-03-03", headers=headers)
    assert del_d3.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10250

    # Delete da manutenção recalcula hodômetro para o abastecimento retroativo (10150)
    del_manut = client.delete(f"/manutencao/delete?manutencao_id={manut_id}", headers=headers)
    assert del_manut.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10150

    # Delete do abastecimento recalcula hodômetro para o Dia 1 (10100)
    del_abast = client.delete(
        f"/abastecimento/delete?abastecimento_id={abast_retro.json()['id']}",
        headers=headers,
    )
    assert del_abast.status_code == 200
    assert client.get(f"/moto/motos_id?moto_id={moto['id']}", headers=headers).json()["quilometragem"] == 10100


def test_listas_vazias_retornam_200_lista_vazia(client: TestClient):
    _, headers, _ = criar_usuario_e_headers(client, email="vazio@teste.com")

    resp_motos = client.get("/moto/motos", headers=headers)
    assert resp_motos.status_code == 200
    assert resp_motos.json() == []

    criar_moto(client, headers)

    for rota in (
        "/abastecimento/list",
        "/manutencao/list",
        "/dia_de_trabalhada/list",
        "/abastecimento/date?data=2026-03-10",
        "/manutencao/date?data=2026-03-10",
    ):
        resp = client.get(rota, headers=headers)
        assert resp.status_code == 200, rota
        assert resp.json() == [], rota
