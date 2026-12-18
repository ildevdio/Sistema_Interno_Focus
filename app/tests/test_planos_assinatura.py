"""Testes da base comercial: trial de 14 dias, planos e limites."""

from datetime import datetime, timedelta, timezone


def _criar_empresa(client, admin, nome):
    resposta = client.post(
        "/api/empresas/", headers=admin["headers"], json={"nome": nome}
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _criar_plano(client, admin, nome, **campos):
    payload = {"nome": nome, "descricao": "Plano de teste", "preco_mensal": 10, **campos}
    resposta = client.post("/api/planos/", headers=admin["headers"], json=payload)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _definir_assinatura(client, admin, empresa_id, **campos):
    resposta = client.patch(
        f"/api/assinatura/empresa/{empresa_id}",
        headers=admin["headers"],
        json=campos,
    )
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def _criar_usuario_na_empresa(client, admin, empresa_id, email):
    return client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": f"Usuario {email}",
            "email": email,
            "senha": "Senha123",
            "perfil": "ADMIN",
            "tipo_acesso": "CLIENTE",
            "empresa_id": empresa_id,
        },
    )


def _login(client, email):
    resposta = client.post(
        "/api/auth/login", json={"email": email, "senha": "Senha123"}
    )
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


def test_empresa_nova_recebe_trial_de_14_dias(client, admin):
    empresa = _criar_empresa(client, admin, "Empresa Trial")

    resposta = client.get(
        f"/api/assinatura/empresa/{empresa['id']}", headers=admin["headers"]
    )
    assert resposta.status_code == 200, resposta.text
    assinatura = resposta.json()
    assert assinatura["status"] == "TRIAL"
    assert assinatura["dias_restantes_trial"] in (13, 14)
    assert assinatura["plano"]["interno"] is False
    assert assinatura["empresa_nome"] == "Empresa Trial"

    # A empresa interna (id 1) usa o plano interno, sem trial.
    resposta = client.get("/api/assinatura/empresa/1", headers=admin["headers"])
    assert resposta.status_code == 200
    interna = resposta.json()
    assert interna["plano"]["interno"] is True
    assert interna["status"] == "ATIVA"


def test_limite_de_usuarios_do_plano(client, admin):
    plano = _criar_plano(client, admin, "Mini Usuarios", max_usuarios=1)
    empresa = _criar_empresa(client, admin, "Empresa Limite Usuarios")
    _definir_assinatura(client, admin, empresa["id"], plano_id=plano["id"], status="ATIVA")

    primeira = _criar_usuario_na_empresa(
        client, admin, empresa["id"], "limite1@example.com"
    )
    assert primeira.status_code == 201, primeira.text

    segunda = _criar_usuario_na_empresa(
        client, admin, empresa["id"], "limite2@example.com"
    )
    assert segunda.status_code == 402, segunda.text
    assert "Limite" in segunda.json()["detail"]


def test_limite_de_armazenamento_do_plano(client, admin):
    plano = _criar_plano(client, admin, "Mini Storage", max_storage_mb=1)
    empresa = _criar_empresa(client, admin, "Empresa Limite Storage")
    _definir_assinatura(client, admin, empresa["id"], plano_id=plano["id"], status="ATIVA")

    resposta = _criar_usuario_na_empresa(
        client, admin, empresa["id"], "storage@example.com"
    )
    assert resposta.status_code == 201, resposta.text
    headers = _login(client, "storage@example.com")

    conteudo = b"x" * (900 * 1024)
    resposta = client.post(
        "/api/arquivos/upload",
        headers=headers,
        files={"arquivo": ("grande.txt", conteudo, "text/plain")},
        data={"titulo": "Arquivo grande"},
    )
    assert resposta.status_code == 201, resposta.text

    resposta = client.post(
        "/api/arquivos/upload",
        headers=headers,
        files={"arquivo": ("grande2.txt", conteudo, "text/plain")},
        data={"titulo": "Arquivo grande 2"},
    )
    assert resposta.status_code == 402, resposta.text
    assert "rmazenamento" in resposta.json()["detail"]


def test_trial_vencido_bloqueia_escrita_mas_nao_leitura(client, admin):
    empresa = _criar_empresa(client, admin, "Empresa Trial Vencido")
    resposta = _criar_usuario_na_empresa(
        client, admin, empresa["id"], "vencido@example.com"
    )
    assert resposta.status_code == 201, resposta.text
    headers = _login(client, "vencido@example.com")

    passado = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    _definir_assinatura(
        client, admin, empresa["id"], status="TRIAL", trial_fim=passado
    )

    # Leitura continua liberada e o status efetivo aparece como VENCIDA.
    resposta = client.get("/api/assinatura/minha", headers=headers)
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["status_efetivo"] == "VENCIDA"

    assert client.get("/api/arquivos/", headers=headers).status_code == 200

    # Escrita bloqueada com 402.
    resposta = client.post(
        "/api/arquivos/upload",
        headers=headers,
        files={"arquivo": ("a.txt", b"conteudo", "text/plain")},
        data={"titulo": "Arquivo a"},
    )
    assert resposta.status_code == 402, resposta.text
