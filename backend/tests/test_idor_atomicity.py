from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.app.database.db import get_db
from backend.app.main import app
from backend.app.models.abastecimento_model import Abastecimento
from backend.app.models.dia_de_trabalho_model import Dia_de_trabalho
from backend.app.models.manutencao_model import Manutencao
from backend.app.models.moto_model import Moto
from backend.app.models.motoboy_model import Motoboy
from backend.tests.conftest import (
    TestingSessionLocal,
    criar_moto,
    criar_usuario_e_headers,
)


def test_anti_idor_entre_dois_motoboys(client: TestClient):
    _, headers_a, _ = criar_usuario_e_headers(client, email="idor-a@teste.com")
    _, headers_b, _ = criar_usuario_e_headers(client, email="idor-b@teste.com")

    moto_a = criar_moto(client, headers_a, modelo="CG A", quilometragem=10000)
    criar_moto(client, headers_b, modelo="Fazer B", quilometragem=5000)

    dia_a = client.post(
        "/dia_de_trabalhada/create",
        headers=headers_a,
        json={
            "data_trabalhada": "2026-03-10",
            "quilometragem_inicial": 10000,
            "quilometragem_final": 10120,
            "ganho_bruto": 250.0,
        },
    )
    assert dia_a.status_code == 200
    dia_a_id = dia_a.json()["id"]

    abast_a = client.post(
        "/abastecimento/create",
        headers=headers_a,
        json={
            "data": "2026-03-10",
            "posto": "Posto A",
            "litros": 5.0,
            "valor": 30.0,
            "tanque_completo": True,
            "quilometragem_abastecimento": 10050,
        },
    )
    assert abast_a.status_code == 200
    abast_a_id = abast_a.json()["id"]

    manut_a = client.post(
        "/manutencao/create",
        headers=headers_a,
        json={
            "data_manutencao": "2026-03-10",
            "tipo": "Troca de óleo",
            "descricao": "Óleo 10W30",
            "valor": 45.0,
            "quilometragem_manutencao": 10080,
        },
    )
    assert manut_a.status_code == 200
    manut_a_id = manut_a.json()["id"]

    # Moto de A não acessível/modificável por B
    assert client.get(f"/moto/motos_id?moto_id={moto_a['id']}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/moto/update?moto_id={moto_a['id']}",
            headers=headers_b,
            json={"marca": "Hack", "modelo": "Hack", "ano": 2025},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/moto/delete?moto_id={moto_a['id']}", headers=headers_b).status_code == 404
    )
    assert (
        client.patch(f"/Motoboy/ativa/moto?moto_id={moto_a['id']}", headers=headers_b).status_code
        == 404
    )

    # Abastecimento de A não visível/modificável por B
    assert client.get("/abastecimento/list", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/abastecimento/update?id={abast_a_id}",
            headers=headers_b,
            json={"posto": "Hack", "litros": 1.0, "valor": 1.0, "tanque_completo": False},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/abastecimento/delete?abastecimento_id={abast_a_id}",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Manutenção de A não visível/modificável por B
    assert client.get("/manutencao/list", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/manutencao/update?id={manut_a_id}",
            headers=headers_b,
            json={"tipo": "Hack", "descricao": "Hack", "valor": 1.0},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/manutencao/delete?manutencao_id={manut_a_id}",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Dia de trabalho de A não visível/modificável por B
    assert client.get("/dia_de_trabalhada/list", headers=headers_b).json() == []
    assert (
        client.get("/dia_de_trabalhada/day_date?data=2026-03-10", headers=headers_b).status_code
        == 404
    )
    assert (
        client.patch(
            f"/dia_de_trabalhada/update?id={dia_a_id}",
            headers=headers_b,
            json={"ganho_bruto": 1.0},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            "/dia_de_trabalhada/delete?dia_date=2026-03-10",
            headers=headers_b,
        ).status_code
        == 404
    )

    # Confirma que dados de A seguem intactos
    assert client.get(f"/moto/motos_id?moto_id={moto_a['id']}", headers=headers_a).json()["modelo"] == "CG A"
    assert len(client.get("/abastecimento/list", headers=headers_a).json()) == 1
    assert len(client.get("/manutencao/list", headers=headers_a).json()) == 1
    assert len(client.get("/dia_de_trabalhada/list", headers=headers_a).json()) == 1


def _forcar_falha_no_commit():
    def _override_com_falha():
        db = TestingSessionLocal()

        def _commit_quebrado():
            raise OperationalError("COMMIT", {}, Exception("falha simulada no commit"))

        db.commit = _commit_quebrado
        try:
            yield db
        finally:
            db.close()

    return _override_com_falha


def test_atomicidade_rollback_ao_falhar_commit_criar_moto(client: TestClient, db_session: Session):
    usuario, headers, _ = criar_usuario_e_headers(client, email="atom-moto@teste.com")

    override_original = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = _forcar_falha_no_commit()
    try:
        with TestClient(app, raise_server_exceptions=False) as client_erro:
            resp = client_erro.post(
                "/moto/create",
                headers=headers,
                json={
                    "marca": "Honda",
                    "modelo": "CG Atom",
                    "ano": 2024,
                    "quilometragem": 1000,
                    "consumo": 35.0,
                },
            )
            assert resp.status_code == 500
    finally:
        app.dependency_overrides[get_db] = override_original

    db_session.expire_all()
    assert db_session.query(Moto).filter(Moto.motoboy_id == usuario["id"]).count() == 0
    motoboy_db = db_session.query(Motoboy).filter(Motoboy.id == usuario["id"]).one()
    assert motoboy_db.moto_ativa is None


def test_atomicidade_rollback_ao_falhar_commit_registros_com_hodometro(
    client: TestClient,
    db_session: Session,
):
    _, headers, _ = criar_usuario_e_headers(client, email="atom-reg@teste.com")
    moto = criar_moto(client, headers, quilometragem=10000)

    override_original = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = _forcar_falha_no_commit()
    try:
        with TestClient(app, raise_server_exceptions=False) as client_erro:
            resp_dia = client_erro.post(
                "/dia_de_trabalhada/create",
                headers=headers,
                json={
                    "data_trabalhada": str(date(2026, 3, 15)),
                    "quilometragem_inicial": 10000,
                    "quilometragem_final": 10200,
                    "ganho_bruto": 300.0,
                },
            )
            assert resp_dia.status_code == 500

            resp_abast = client_erro.post(
                "/abastecimento/create",
                headers=headers,
                json={
                    "data": str(date(2026, 3, 15)),
                    "posto": "Posto Rollback",
                    "litros": 5.0,
                    "valor": 30.0,
                    "tanque_completo": True,
                    "quilometragem_abastecimento": 10300,
                },
            )
            assert resp_abast.status_code == 500

            resp_manut = client_erro.post(
                "/manutencao/create",
                headers=headers,
                json={
                    "data_manutencao": str(date(2026, 3, 15)),
                    "tipo": "Revisão",
                    "descricao": "Teste",
                    "valor": 50.0,
                    "quilometragem_manutencao": 10400,
                },
            )
            assert resp_manut.status_code == 500
    finally:
        app.dependency_overrides[get_db] = override_original

    db_session.expire_all()
    moto_db = db_session.query(Moto).filter(Moto.id == moto["id"]).one()
    assert moto_db.quilometragem == 10000
    assert db_session.query(Dia_de_trabalho).count() == 0
    assert db_session.query(Abastecimento).count() == 0
    assert db_session.query(Manutencao).count() == 0
