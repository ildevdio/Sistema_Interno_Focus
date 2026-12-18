"""Testes da categoria Sessões: configuração do backlog e sessões kanban.

Cobre o CRUD de tipos, etapas e campos (com permissões), a validação dos
valores configurados ao criar itens, o vínculo de itens às sessões, os
campos extras em JSON e o retorno dos itens à aba "Geral" ao excluir a sessão.
"""


def test_configuracao_de_tipos_etapas_e_campos(client, admin, membro):
    """Administradores configuram tipos/etapas/campos; membros apenas leem."""
    leitura = client.get("/api/backlog-config/tipos", headers=membro["headers"])
    assert leitura.status_code == 200

    proibido = client.post(
        "/api/backlog-config/tipos", headers=membro["headers"], json={"nome": "X"}
    )
    assert proibido.status_code == 403

    tipo = client.post(
        "/api/backlog-config/tipos",
        headers=admin["headers"],
        json={"nome": "suporte", "cor": "blue"},
    )
    assert tipo.status_code == 201, tipo.text
    tipo_id = tipo.json()["id"]
    # Nomes são normalizados em maiúsculas.
    assert tipo.json()["nome"] == "SUPORTE"

    etapa = client.post(
        "/api/backlog-config/etapas",
        headers=admin["headers"],
        json={"nome": "em teste"},
    )
    assert etapa.status_code == 201
    assert etapa.json()["nome"] == "EM TESTE"

    campo = client.post(
        "/api/backlog-config/campos",
        headers=admin["headers"],
        json={"nome": "Cliente", "tipo_campo": "TEXTO", "obrigatorio": True},
    )
    assert campo.status_code == 201, campo.text
    assert campo.json()["obrigatorio"] is True

    # Com tipos configurados, o item só aceita um deles.
    invalido = client.post(
        "/api/backlog/",
        headers=membro["headers"],
        json={"titulo": "Tipo fora da config", "tipo": "BUG"},
    )
    assert invalido.status_code == 422

    # Com etapas configuradas, a etapa do item também precisa existir.
    valido = client.post(
        "/api/backlog/",
        headers=membro["headers"],
        json={"titulo": "Item com tipo novo", "tipo": "SUPORTE", "status": "EM TESTE"},
    )
    assert valido.status_code == 201, valido.text

    item = valido.json()
    etapa_invalida = client.patch(
        f"/api/backlog/{item['id']}/status",
        headers=membro["headers"],
        json={"status": "PENDENTE"},
    )
    assert etapa_invalida.status_code == 422

    movido = client.patch(
        f"/api/backlog/{item['id']}/status",
        headers=membro["headers"],
        json={"status": "EM TESTE"},
    )
    assert movido.status_code == 200, movido.text
    assert movido.json()["status"] == "EM TESTE"

    # Limpeza: remove item e configuração para não afetar outros testes.
    client.delete(f"/api/backlog/{item['id']}", headers=admin["headers"])
    client.delete(f"/api/backlog-config/tipos/{tipo_id}", headers=admin["headers"])
    client.delete(
        f"/api/backlog-config/etapas/{etapa.json()['id']}", headers=admin["headers"]
    )
    client.delete(
        f"/api/backlog-config/campos/{campo.json()['id']}", headers=admin["headers"]
    )


def test_sessoes_kanban_e_campos_extras(client, admin, membro):
    """Sessões viram abas e agrupam itens; exclusão devolve itens para Geral."""
    criada = client.post(
        "/api/backlog-config/sessoes",
        headers=membro["headers"],
        json={"nome": "Sprint 1", "descricao": "Primeira sprint"},
    )
    assert criada.status_code == 201, criada.text
    sessao = criada.json()

    listagem = client.get("/api/backlog-config/sessoes", headers=membro["headers"])
    assert listagem.status_code == 200
    assert any(item["id"] == sessao["id"] for item in listagem.json())

    item = client.post(
        "/api/backlog/",
        headers=membro["headers"],
        json={
            "titulo": "Item da sprint",
            "tipo": "BUG",
            "sessao_id": sessao["id"],
            "campos_extras": {"cliente": "ACME", "urgencia": 3},
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["id"]
    assert item.json()["sessao_id"] == sessao["id"]
    assert item.json()["campos_extras"] == {"cliente": "ACME", "urgencia": 3}

    da_sessao = client.get(
        f"/api/backlog/?sessao_id={sessao['id']}", headers=membro["headers"]
    )
    assert da_sessao.status_code == 200
    assert da_sessao.json()["total"] >= 1
    assert all(i["sessao_id"] == sessao["id"] for i in da_sessao.json()["items"])

    geral = client.get("/api/backlog/?sem_sessao=true", headers=membro["headers"])
    assert geral.status_code == 200
    assert all(i["sessao_id"] is None for i in geral.json()["items"])

    # Sessão inexistente é rejeitada.
    orfao = client.post(
        "/api/backlog/",
        headers=membro["headers"],
        json={"titulo": "Item órfão", "tipo": "BUG", "sessao_id": 99999},
    )
    assert orfao.status_code == 404

    # Excluir a sessão devolve o item para "Geral" (FK SET NULL).
    removida = client.delete(
        f"/api/backlog-config/sessoes/{sessao['id']}", headers=membro["headers"]
    )
    assert removida.status_code == 200
    consultado = client.get(f"/api/backlog/{item_id}", headers=membro["headers"])
    assert consultado.status_code == 200
    assert consultado.json()["sessao_id"] is None

    client.delete(f"/api/backlog/{item_id}", headers=admin["headers"])
