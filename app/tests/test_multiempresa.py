"""Testes de isolamento multiempresa (workspaces).

Garante que dados criados por uma empresa não vazam para outra: listagens,
download de arquivos, usuários, além das restrições de módulo e de criação de
acesso interno apenas pela Focus.
"""


def _criar_empresa_e_cliente(client, admin, nome, email):
    """Cria uma empresa e um administrador cliente vinculado a ela."""
    resposta = client.post(
        "/api/empresas/",
        headers=admin["headers"],
        json={"nome": nome, "ativo": True},
    )
    assert resposta.status_code == 201, resposta.text
    empresa = resposta.json()

    resposta = client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": f"Admin {nome}",
            "email": email,
            "senha": "Senha123",
            "perfil": "ADMIN",
            "tipo_acesso": "CLIENTE",
            "empresa_id": empresa["id"],
        },
    )
    assert resposta.status_code == 201, resposta.text
    usuario = resposta.json()
    assert usuario["empresa_id"] == empresa["id"]

    login = client.post(
        "/api/auth/login",
        json={"email": email, "senha": "Senha123"},
    )
    assert login.status_code == 200, login.text
    tokens = login.json()
    return empresa, {
        "id": usuario["id"],
        "headers": {"Authorization": f"Bearer {tokens['access_token']}"},
    }


def test_isolamento_de_dados_entre_empresas(client, admin):
    empresa_a, cliente_a = _criar_empresa_e_cliente(
        client, admin, "Empresa A", "admin.a@example.com"
    )
    empresa_b, cliente_b = _criar_empresa_e_cliente(
        client, admin, "Empresa B", "admin.b@example.com"
    )
    assert empresa_a["id"] != empresa_b["id"]

    # Item de backlog criado pela Focus (empresa padrão).
    resposta = client.post(
        "/api/backlog/",
        headers=admin["headers"],
        json={"titulo": "Item da Focus", "tipo": "FEATURE"},
    )
    assert resposta.status_code == 201, resposta.text
    item_focus = resposta.json()

    # Item de backlog criado pela Empresa A.
    resposta = client.post(
        "/api/backlog/",
        headers=cliente_a["headers"],
        json={"titulo": "Item da Empresa A", "tipo": "FEATURE"},
    )
    assert resposta.status_code == 201, resposta.text
    item_a = resposta.json()

    # A Empresa B não enxerga itens da Focus nem da Empresa A.
    resposta = client.get("/api/backlog/", headers=cliente_b["headers"])
    assert resposta.status_code == 200, resposta.text
    titulos = [item["titulo"] for item in resposta.json()["items"]]
    assert "Item da Focus" not in titulos
    assert "Item da Empresa A" not in titulos

    # A Empresa A enxerga apenas o próprio item.
    resposta = client.get("/api/backlog/", headers=cliente_a["headers"])
    titulos = [item["titulo"] for item in resposta.json()["items"]]
    assert titulos == ["Item da Empresa A"]

    # Acesso direto por id também é bloqueado (404 em outra empresa).
    resposta = client.get(
        f"/api/backlog/{item_focus['id']}", headers=cliente_a["headers"]
    )
    assert resposta.status_code == 404, resposta.text
    resposta = client.get(
        f"/api/backlog/{item_a['id']}", headers=cliente_b["headers"]
    )
    assert resposta.status_code == 404, resposta.text


def test_isolamento_de_arquivos_e_download(client, admin):
    _, cliente_a = _criar_empresa_e_cliente(
        client, admin, "Empresa Arquivos A", "arquivos.a@example.com"
    )
    _, cliente_b = _criar_empresa_e_cliente(
        client, admin, "Empresa Arquivos B", "arquivos.b@example.com"
    )

    resposta = client.post(
        "/api/arquivos/upload",
        headers=admin["headers"],
        files={"arquivo": ("segredo.txt", b"conteudo da focus", "text/plain")},
        data={"titulo": "Segredo Focus"},
    )
    assert resposta.status_code == 201, resposta.text
    arquivo_focus = resposta.json()

    resposta = client.post(
        "/api/arquivos/upload",
        headers=cliente_a["headers"],
        files={"arquivo": ("a.txt", b"conteudo A", "text/plain")},
        data={"titulo": "Arquivo A"},
    )
    assert resposta.status_code == 201, resposta.text
    arquivo_a = resposta.json()

    # Listagem isolada.
    resposta = client.get("/api/arquivos/", headers=cliente_b["headers"])
    assert resposta.status_code == 200
    titulos = [item["titulo"] for item in resposta.json()["items"]]
    assert titulos == []

    # Download cruzado bloqueado.
    resposta = client.get(
        f"/api/arquivos/{arquivo_focus['id']}/download", headers=cliente_a["headers"]
    )
    assert resposta.status_code == 404
    resposta = client.get(
        f"/api/arquivos/{arquivo_a['id']}/download", headers=cliente_b["headers"]
    )
    assert resposta.status_code == 404

    # O dono consegue baixar normalmente.
    resposta = client.get(
        f"/api/arquivos/{arquivo_a['id']}/download", headers=cliente_a["headers"]
    )
    assert resposta.status_code == 200
    assert resposta.content == b"conteudo A"

    # Estatísticas também respeitam o escopo da empresa.
    resposta = client.get("/api/arquivos/estatisticas", headers=cliente_b["headers"])
    assert resposta.status_code == 200
    assert resposta.json()["total"] == 0


def test_isolamento_de_usuarios(client, admin):
    empresa, cliente = _criar_empresa_e_cliente(
        client, admin, "Empresa Usuarios", "usuarios.admin@example.com"
    )

    resposta = client.get("/api/usuarios/", headers=cliente["headers"])
    assert resposta.status_code == 200, resposta.text
    emails = [usuario["email"] for usuario in resposta.json()["items"]]
    assert emails == ["usuarios.admin@example.com"]
    assert admin["email"] not in emails

    # Admin de cliente não consulta usuário de outra empresa.
    resposta = client.get(
        f"/api/usuarios/{admin['id']}", headers=cliente["headers"]
    )
    assert resposta.status_code == 404

    # Mesmo enviando tipo_acesso FOCUS, o usuário criado nasce CLIENTE na
    # empresa do criador.
    resposta = client.post(
        "/api/usuarios/",
        headers=cliente["headers"],
        json={
            "nome_completo": "Membro Cliente",
            "email": "membro.cliente@example.com",
            "senha": "Senha123",
            "perfil": "MEMBRO",
            "tipo_acesso": "FOCUS",
        },
    )
    assert resposta.status_code == 201, resposta.text
    criado = resposta.json()
    assert criado["tipo_acesso"] == "CLIENTE"
    assert criado["empresa_id"] == empresa["id"]


def test_restricoes_de_modulos_e_admin(client, admin):
    _, cliente = _criar_empresa_e_cliente(
        client, admin, "Empresa Modulos", "modulos.admin@example.com"
    )

    # Módulos internos bloqueados para acesso Cliente.
    assert client.get("/api/mensalidades/", headers=cliente["headers"]).status_code == 403
    assert client.get("/api/auditoria/", headers=cliente["headers"]).status_code == 403

    # Gestão de empresas é exclusiva de administradores internos da Focus.
    resposta = client.post(
        "/api/empresas/",
        headers=cliente["headers"],
        json={"nome": "Empresa Pirata"},
    )
    assert resposta.status_code == 403

    # A própria empresa continua consultável.
    resposta = client.get("/api/empresas/minha", headers=cliente["headers"])
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Empresa Modulos"
