"""Testes dos fluxos de convite, recuperação de senha, onboarding e empresa inativa."""

from urllib.parse import parse_qs, urlparse


def _token_do_link(link: str) -> str:
    """Extrai o token do link devolvido em ambiente de desenvolvimento."""
    assert link, "link deveria vir no corpo em desenvolvimento"
    return parse_qs(urlparse(link).query)["token"][0]


def test_fluxo_completo_de_convite(client, admin):
    resposta = client.post(
        "/api/usuarios/convite",
        headers=admin["headers"],
        json={
            "nome_completo": "Convidado Teste",
            "email": "convidado@example.com",
            "perfil": "MEMBRO",
        },
    )
    assert resposta.status_code == 201, resposta.text
    corpo = resposta.json()
    # Sem SMTP configurado nos testes, o link volta no corpo (ambiente dev).
    assert corpo["email_enviado"] is False
    token = _token_do_link(corpo["link"])
    assert corpo["usuario"]["deve_trocar_senha"] is True

    # Define a senha pelo convite.
    resposta = client.post(
        "/api/auth/aceitar-convite",
        json={"token": token, "nova_senha": "NovaSenha123"},
    )
    assert resposta.status_code == 200, resposta.text

    # Login funciona com a nova senha.
    resposta = client.post(
        "/api/auth/login",
        json={"email": "convidado@example.com", "senha": "NovaSenha123"},
    )
    assert resposta.status_code == 200, resposta.text

    # O token é de uso único.
    resposta = client.post(
        "/api/auth/aceitar-convite",
        json={"token": token, "nova_senha": "OutraSenha123"},
    )
    assert resposta.status_code == 400


def test_recuperacao_de_senha(client, admin):
    # Usuário dedicado para não alterar a senha do admin compartilhado.
    resposta = client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": "Recupera Senha",
            "email": "recupera@example.com",
            "senha": "Senha123",
            "perfil": "MEMBRO",
        },
    )
    assert resposta.status_code == 201, resposta.text

    # E-mail inexistente responde igual (sem enumerar contas) e sem link.
    resposta = client.post("/api/auth/esqueci-senha", json={"email": "naoexiste@example.com"})
    assert resposta.status_code == 200
    assert resposta.json()["link"] is None

    resposta = client.post("/api/auth/esqueci-senha", json={"email": "recupera@example.com"})
    assert resposta.status_code == 200, resposta.text
    token = _token_do_link(resposta.json()["link"])

    resposta = client.post(
        "/api/auth/resetar-senha",
        json={"token": token, "nova_senha": "Redefinida123"},
    )
    assert resposta.status_code == 200, resposta.text

    # Senha antiga deixa de funcionar; a nova funciona.
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "recupera@example.com", "senha": "Senha123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "recupera@example.com", "senha": "Redefinida123"},
        ).status_code
        == 200
    )


def test_onboarding_cria_workspace_e_admin(client):
    resposta = client.post(
        "/api/auth/onboarding",
        json={
            "empresa_nome": "Workspace Onboarding",
            "nome_completo": "Admin Onboarding",
            "email": "onboarding@example.com",
            "senha": "Senha123",
        },
    )
    assert resposta.status_code == 201, resposta.text
    criado = resposta.json()
    assert criado["perfil"] == "ADMIN"
    assert criado["tipo_acesso"] == "CLIENTE"
    assert criado["empresa_id"] is not None

    resposta = client.post(
        "/api/auth/login",
        json={"email": "onboarding@example.com", "senha": "Senha123"},
    )
    assert resposta.status_code == 200, resposta.text


def test_concluir_treinamento_de_primeiro_acesso(client, admin):
    resposta = client.post(
        "/api/usuarios/me/treinamento-concluido", headers=admin["headers"]
    )
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["onboarding_concluido"] is True

    # Persistido no banco.
    resposta = client.get("/api/usuarios/me", headers=admin["headers"])
    assert resposta.json()["onboarding_concluido"] is True


def test_empresa_inativa_bloqueia_login_e_sessao(client, admin):
    resposta = client.post(
        "/api/empresas/", headers=admin["headers"], json={"nome": "Empresa Inativa"}
    )
    assert resposta.status_code == 201, resposta.text
    empresa = resposta.json()

    resposta = client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": "Admin Inativa",
            "email": "inativa@example.com",
            "senha": "Senha123",
            "perfil": "ADMIN",
            "tipo_acesso": "CLIENTE",
            "empresa_id": empresa["id"],
        },
    )
    assert resposta.status_code == 201, resposta.text

    login = client.post(
        "/api/auth/login",
        json={"email": "inativa@example.com", "senha": "Senha123"},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Desativa a empresa: login e sessões existentes deixam de funcionar.
    resposta = client.patch(
        f"/api/empresas/{empresa['id']}",
        headers=admin["headers"],
        json={"ativo": False},
    )
    assert resposta.status_code == 200, resposta.text

    resposta = client.post(
        "/api/auth/login",
        json={"email": "inativa@example.com", "senha": "Senha123"},
    )
    assert resposta.status_code == 403

    resposta = client.get("/api/auth/me", headers=headers)
    assert resposta.status_code == 403
