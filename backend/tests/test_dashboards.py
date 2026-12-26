from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.service.dashboard_service import dashboard_dia_service
from backend.tests.conftest import criar_moto, criar_usuario_e_headers


def test_dashboard_resumo_sem_e_com_registros_e_divisao_por_zero(
    client: TestClient,
    db_session: Session,
):
    usuario, headers, _ = criar_usuario_e_headers(client, email="dash-resumo@teste.com")
    moto = criar_moto(client, headers, quilometragem=10000)

    # Sem dia trabalhado na data -> 404
    resp_sem_dia = client.get("/dashboard/resumo?data=2026-03-10", headers=headers)
    assert resp_sem_dia.status_code == 404

    # Registro antigo (fora da janela de 30 dias: 2026-02-01 vs 2026-03-10) não deve entrar
    client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-02-01",
            "quilometragem_inicial": 10000,
            "quilometragem_final": 10100,
            "ganho_bruto": 100.00,
        },
    )
    client.post(
        "/abastecimento/create",
        headers=headers,
        json={
            "data": "2026-02-01",
            "posto": "Antigo",
            "litros": 10.0,
            "valor": 999.00,
            "quilometragem_abastecimento": 10050,
        },
    )

    # Dia sem gastos na janela de 30 dias
    client.post(
        "/dia_de_trabalhada/create",
        headers=headers,
        json={
            "data_trabalhada": "2026-03-10",
            "quilometragem_inicial": 10100,
            "quilometragem_final": 10200,
            "ganho_bruto": 300.00,
        },
    )
    resp_sem_gastos = client.get("/dashboard/resumo?data=2026-03-10", headers=headers)
    assert resp_sem_gastos.status_code == 200
    assert resp_sem_gastos.json() == {
        "lucro_bruto": "300.00",
        "gasto_combustivel_km": "0.00",
        "gasto_manutencao_km": "0.00",
        "km_rodados": 100,
        "gasto_media_abastecimento": "0.00",
        "gasto_medio_manutencao": "0.00",
        "lucro_liquido": "300.00",
    }

    # Adiciona abastecimento e manutenção na janela de 30 dias (dízima testando ROUND_HALF_UP)
    client.post(
        "/abastecimento/create",
        headers=headers,
        json={
            "data": "2026-03-10",
            "posto": "Posto Central",
            "litros": 8.0,
            "valor": 50.00,
            "quilometragem_abastecimento": 10150,
        },
    )
    client.post(
        "/manutencao/create",
        headers=headers,
        json={
            "data_manutencao": "2026-03-10",
            "tipo": "Revisão",
            "descricao": "Óleo",
            "valor": 20.00,
            "quilometragem_manutencao": 10180,
        },
    )
    resp_com_gastos = client.get("/dashboard/resumo?data=2026-03-10", headers=headers)
    assert resp_com_gastos.status_code == 200
    assert resp_com_gastos.json() == {
        "lucro_bruto": "300.00",
        "gasto_combustivel_km": "0.50",
        "gasto_manutencao_km": "0.20",
        "km_rodados": 100,
        "gasto_media_abastecimento": "50.00",
        "gasto_medio_manutencao": "20.00",
        "lucro_liquido": "230.00",
    }

    # Divisão por zero segura quando km_periodo == 0
    dia_zero = Dia_de_trabalho(
        data_trabalhada=date(2026, 6, 1),
        quilometragem_inicial=10200,
        quilometragem_final=10200,
        ganho_bruto=Decimal("100.00"),
        moto_id=moto["id"],
    )
    db_session.add(dia_zero)
    db_session.commit()

    resumo_zero = dashboard_dia_service(db_session, usuario["id"], date(2026, 6, 1))
    assert resumo_zero.km_rodados == 0
    assert resumo_zero.gasto_combustivel_km == Decimal("0.00")
    assert resumo_zero.gasto_manutencao_km == Decimal("0.00")
    assert resumo_zero.lucro_liquido == Decimal("100.00")


def test_dashboard_relatorio_agregacao_decimal_periodo_vazio_e_limites(client: TestClient):
    _, headers, _ = criar_usuario_e_headers(client, email="dash-rel@teste.com")
    criar_moto(client, headers, quilometragem=10000)

    # Período vazio -> tudo zerado em Decimal 0.00
    resp_vazio = client.get(
        "/dashboard/relatorio?data_inicio=2026-03-01&data_fim=2026-03-31",
        headers=headers,
    )
    assert resp_vazio.status_code == 200
    assert resp_vazio.json() == {
        "data_inicio": "2026-03-01",
        "data_fim": "2026-03-31",
        "total_dias_trabalhados": 0,
        "ganhos": "0.00",
        "gasto_combustivel": "0.00",
        "gasto_manutencao": "0.00",
        "gastos": "0.00",
        "lucro_liquido": "0.00",
        "km_rodados": 0,
        "media_ganhos_por_dia": "0.00",
        "media_gastos_por_dia": "0.00",
        "lucro_medio_por_dia": "0.00",
        "custo_por_km": "0.00",
    }

    # Popula 3 dias no período e 1 dia fora do período
    for data_str, km_ini, km_fim, ganho in (
        ("2026-02-28", 10000, 10050, 90.00),
        ("2026-03-01", 10050, 10150, 200.35),
        ("2026-03-05", 10150, 10200, 150.15),
        ("2026-03-10", 10200, 10300, 149.50),
    ):
        resp_d = client.post(
            "/dia_de_trabalhada/create",
            headers=headers,
            json={
                "data_trabalhada": data_str,
                "quilometragem_inicial": km_ini,
                "quilometragem_final": km_fim,
                "ganho_bruto": ganho,
            },
        )
        assert resp_d.status_code == 200

    # Ganhos no período (03-01..03-31) = 200.35 + 150.15 + 149.50 = 500.00; km = 100 + 50 + 100 = 250
    client.post(
        "/abastecimento/create",
        headers=headers,
        json={
            "data": "2026-03-01",
            "posto": "Posto 1",
            "litros": 5.0,
            "valor": 55.25,
            "quilometragem_abastecimento": 10100,
        },
    )
    client.post(
        "/abastecimento/create",
        headers=headers,
        json={
            "data": "2026-03-10",
            "posto": "Posto 2",
            "litros": 4.0,
            "valor": 44.75,
            "quilometragem_abastecimento": 10250,
        },
    )
    client.post(
        "/manutencao/create",
        headers=headers,
        json={
            "data_manutencao": "2026-03-05",
            "tipo": "Troca de óleo",
            "descricao": "Óleo",
            "valor": 35.00,
            "quilometragem_manutencao": 10180,
        },
    )

    resp_rel = client.get(
        "/dashboard/relatorio?data_inicio=2026-03-01&data_fim=2026-03-31",
        headers=headers,
    )
    assert resp_rel.status_code == 200
    # ganhos = 500.00, comb = 100.00, manut = 35.00, gastos = 135.00, lucro = 365.00
    # dias = 3 -> media_ganhos = 166.67, media_gastos = 45.00, lucro_medio = 121.67
    # km = 250 -> custo_por_km = 135 / 250 = 0.54
    assert resp_rel.json() == {
        "data_inicio": "2026-03-01",
        "data_fim": "2026-03-31",
        "total_dias_trabalhados": 3,
        "ganhos": "500.00",
        "gasto_combustivel": "100.00",
        "gasto_manutencao": "35.00",
        "gastos": "135.00",
        "lucro_liquido": "365.00",
        "km_rodados": 250,
        "media_ganhos_por_dia": "166.67",
        "media_gastos_por_dia": "45.00",
        "lucro_medio_por_dia": "121.67",
        "custo_por_km": "0.54",
    }

    # Exatamente 366 dias (ano bissexto 2024) -> 200
    resp_366 = client.get(
        "/dashboard/relatorio?data_inicio=2024-01-01&data_fim=2024-12-31",
        headers=headers,
    )
    assert resp_366.status_code == 200

    # 367 dias -> 400
    resp_367 = client.get(
        "/dashboard/relatorio?data_inicio=2024-01-01&data_fim=2025-01-01",
        headers=headers,
    )
    assert resp_367.status_code == 400
    assert "366" in resp_367.json()["detail"]

    # data_inicio > data_fim -> 400
    resp_inv = client.get(
        "/dashboard/relatorio?data_inicio=2026-04-10&data_fim=2026-04-01",
        headers=headers,
    )
    assert resp_inv.status_code == 400
