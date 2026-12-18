"""Testes do cadastro de conta sem empresa e do fluxo de vínculo."""


def _cadastrar(client, email, nome="Novo Usuario"):
    resposta = client.post(
        "/api/auth/cadastro",
        json={"nome_completo": nome, "email": email, "senha": "Senha123"},
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _login(client, email):
    resposta = client.post(
        "/api/auth/login", json={"email": email, "senha": "Senha123"}
    )
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


def test_conta_nova_fica_sem_empresa_e_sem_dados(client, admin):
    # ``admin`` garante o bootstrap antes do cadastro (o cadastro inicial
    # público só funciona com o banco vazio).
    assert admin["id"]
    criado = _cadastrar(client, "semempresa@example.com")
    assert criado["empresa_id"] is None

    headers = _login(client, "semempresa@example.com")

    # Dados de módulos ficam bloqueados até o vínculo.
    assert client.get("/api/arquivos/", headers=headers).status_code == 403
    assert client.get("/api/backlog/", headers=headers).status_code == 403
    assert client.get("/api/assinatura/minha", headers=headers).status_code == 403

    # O próprio perfil continua acessível.
    resposta = client.get("/api/auth/me", headers=headers)
    assert resposta.status_code == 200
    assert resposta.json()["empresa_id"] is None


def test_solicitar_entrada_e_aprovada_pelo_admin(client, admin):
    _cadastrar(client, "convite@example.com")
    headers = _login(client, "convite@example.com")

    # Código inválido -> 404.
    resposta = client.post(
        "/api/onboarding/solicitar-entrada",
        headers=headers,
        json={"codigo": "empresa-que-nao-existe"},
    )
    assert resposta.status_code == 404

    # A empresa do admin de teste usa o slug "focus".
    resposta = client.post(
        "/api/onboarding/solicitar-entrada",
        headers=headers,
        json={"codigo": "focus", "mensagem": "Sou da equipe."},
    )
    assert resposta.status_code == 201, resposta.text
    solicitacao = resposta.json()
    assert solicitacao["status"] == "PENDENTE"
    assert solicitacao["empresa_nome"] == "Focus Solutions"

    # Pedido duplicado é recusado.
    resposta = client.post(
        "/api/onboarding/solicitar-entrada",
        headers=headers,
        json={"codigo": "focus"},
    )
    assert resposta.status_code == 409

    # O admin da empresa enxerga o pedido e aprova.
    resposta = client.get("/api/solicitacoes-entrada/", headers=admin["headers"])
    assert resposta.status_code == 200, resposta.text
    ids = [item["id"] for item in resposta.json()["items"]]
    assert solicitacao["id"] in ids

    resposta = client.patch(
        f"/api/solicitacoes-entrada/{solicitacao['id']}",
        headers=admin["headers"],
        json={"status": "APROVADA"},
    )
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["status"] == "APROVADA"

    # Usuário vinculado: /me reflete a empresa e os dados liberam.
    resposta = client.get("/api/auth/me", headers=headers)
    assert resposta.json()["empresa_id"] == 1
    assert client.get("/api/arquivos/", headers=headers).status_code == 200

    # Não é possível decidir duas vezes.
    resposta = client.patch(
        f"/api/solicitacoes-entrada/{solicitacao['id']}",
        headers=admin["headers"],
        json={"status": "RECUSADA"},
    )
    assert resposta.status_code == 400


def test_admin_de_outra_empresa_nao_decide_solicitacao(client, admin):
    _cadastrar(client, "convite2@example.com")
    headers = _login(client, "convite2@example.com")
    resposta = client.post(
        "/api/onboarding/solicitar-entrada",
        headers=headers,
        json={"codigo": "focus"},
    )
    solicitacao = resposta.json()

    # Empresa e admin de cliente separados.
    resposta = client.post(
        "/api/empresas/", headers=admin["headers"], json={"nome": "Empresa Sem Acesso"}
    )
    empresa = resposta.json()
    resposta = client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": "Admin Outra",
            "email": "outra.admin@example.com",
            "senha": "Senha123",
            "perfil": "ADMIN",
            "tipo_acesso": "CLIENTE",
            "empresa_id": empresa["id"],
        },
    )
    assert resposta.status_code == 201, resposta.text
    headers_outra = _login(client, "outra.admin@example.com")

    resposta = client.patch(
        f"/api/solicitacoes-entrada/{solicitacao['id']}",
        headers=headers_outra,
        json={"status": "APROVADA"},
    )
    assert resposta.status_code == 404


def test_criar_workspace_vincula_como_admin(client):
    _cadastrar(client, "dono@example.com")
    headers = _login(client, "dono@example.com")

    resposta = client.post(
        "/api/onboarding/criar-workspace",
        headers=headers,
        json={"nome": "Workspace do Dono"},
    )
    assert resposta.status_code == 201, resposta.text
    empresa = resposta.json()

    resposta = client.get("/api/auth/me", headers=headers)
    eu = resposta.json()
    assert eu["empresa_id"] == empresa["id"]
    assert eu["perfil"] == "ADMIN"
    assert eu["tipo_acesso"] == "CLIENTE"

    # Já vinculado: não pode criar outro workspace por esta rota.
    resposta = client.post(
        "/api/onboarding/criar-workspace",
        headers=headers,
        json={"nome": "Outro Workspace"},
    )
    assert resposta.status_code == 400

    # Trial de 14 dias criado para o novo workspace.
    resposta = client.get("/api/assinatura/minha", headers=headers)
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["status"] == "TRIAL"
    assert resposta.json()["dias_restantes_trial"] in (13, 14)
