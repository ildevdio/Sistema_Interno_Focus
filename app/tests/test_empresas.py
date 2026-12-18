"""Testes do cadastro de empresas (dados cadastrais, slug e exclusão protegida).

Cobre a normalização de CNPJ/CEP/estado, a geração e regeneração de slug,
a restrição de gestão a administradores internos Focus e as travas de
exclusão (empresa padrão e empresa com usuários vinculados).
"""


def test_cadastro_completo_de_empresa(client, admin, membro):
    """Cria, edita, renomeia e exclui uma empresa sem vínculos."""
    criada = client.post(
        "/api/empresas/",
        headers=admin["headers"],
        json={
            "nome": "Atacado dos Grãos",
            "cnpj": "00.000.000/0000-02",
            "slogan": "Sua loja ideal",
            "cep": "01001-000",
            "logradouro": "Praça da Sé",
            "numero": "100",
            "bairro": "Centro",
            "cidade": "São Paulo",
            "estado": "sp",
            "ativo": True,
        },
    )
    assert criada.status_code == 201, criada.text
    empresa = criada.json()
    # O schema normaliza CNPJ/CEP para dígitos e o estado para a sigla maiúscula.
    assert empresa["cnpj"] == "00000000000002"
    assert empresa["cep"] == "01001000"
    assert empresa["estado"] == "SP"
    assert empresa["slug"] == "atacado-dos-graos"

    consultada = client.get(f"/api/empresas/{empresa['id']}", headers=admin["headers"])
    assert consultada.status_code == 200
    assert consultada.json()["slogan"] == "Sua loja ideal"

    atualizada = client.patch(
        f"/api/empresas/{empresa['id']}",
        headers=admin["headers"],
        json={"slogan": "Novo slogan", "cidade": "Campinas"},
    )
    assert atualizada.status_code == 200, atualizada.text
    assert atualizada.json()["slogan"] == "Novo slogan"
    assert atualizada.json()["cidade"] == "Campinas"

    # Renomear regenera o slug a partir do novo nome.
    renomeada = client.patch(
        f"/api/empresas/{empresa['id']}",
        headers=admin["headers"],
        json={"nome": "Atacado dos Grãos Ltda"},
    )
    assert renomeada.json()["slug"] == "atacado-dos-graos-ltda"

    # CNPJ com quantidade errada de dígitos é rejeitado.
    invalida = client.post(
        "/api/empresas/",
        headers=admin["headers"],
        json={"nome": "Empresa X", "cnpj": "123"},
    )
    assert invalida.status_code == 422

    # Membro não gerencia empresas.
    proibida = client.post(
        "/api/empresas/",
        headers=membro["headers"],
        json={"nome": "Sem permissão"},
    )
    assert proibida.status_code == 403

    removida = client.delete(f"/api/empresas/{empresa['id']}", headers=admin["headers"])
    assert removida.status_code == 200, removida.text


def test_exclusao_de_empresa_protegida(client, admin):
    """Empresa com usuários e empresa padrão não podem ser excluídas."""
    criada = client.post(
        "/api/empresas/",
        headers=admin["headers"],
        json={"nome": "Empresa com gente"},
    )
    assert criada.status_code == 201, criada.text
    empresa = criada.json()

    usuario = client.post(
        "/api/usuarios/",
        headers=admin["headers"],
        json={
            "nome_completo": "Usuário da Empresa",
            "email": "usuario.empresa@example.com",
            "senha": "Senha123",
            "perfil": "MEMBRO",
            "empresa_id": empresa["id"],
        },
    )
    assert usuario.status_code == 201, usuario.text
    assert usuario.json()["empresa_id"] == empresa["id"]

    bloqueada = client.delete(f"/api/empresas/{empresa['id']}", headers=admin["headers"])
    assert bloqueada.status_code == 409, bloqueada.text

    # A empresa padrão (id 1) nunca é excluída.
    padrao = client.get("/api/empresas/minha", headers=admin["headers"]).json()
    negada = client.delete(f"/api/empresas/{padrao['id']}", headers=admin["headers"])
    assert negada.status_code == 400
