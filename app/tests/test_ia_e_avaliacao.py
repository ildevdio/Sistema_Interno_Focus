"""Testes do motor de IA, playground, versionamento e ambiente de avaliação.

Cobre a configuração do chatbot (prompt, parâmetros, provedor), o isolamento
do playground em relação ao histórico de produção, a avaliação humana das
respostas, os snapshots de configuração e a execução de suítes de teste com
veredito automático por cenário.
"""


def _criar_bot(client, admin, **extra):
    """Cria um chatbot ativo via API e devolve o JSON da resposta."""
    payload = {"nome": "Bot IA Teste", "status": "ACTIVE", "modelo": "gpt-4o", **extra}
    resposta = client.post("/api/chatbots/", headers=admin["headers"], json=payload)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_configuracao_e_versionamento(client, admin, membro):
    """Valida os novos campos de configuração e o ciclo de versões do bot."""
    bot = _criar_bot(
        client,
        admin,
        system_prompt="Você é o assistente interno Focus.",
        temperatura=0.2,
        top_p=0.9,
        max_tokens=256,
    )
    assert bot["provedor"] == "simulado"
    assert bot["temperatura"] == 0.2
    assert bot["max_tokens"] == 256

    # Atualização parcial: "" limpa o system_prompt (campo limpável).
    atualizado = client.patch(
        f"/api/chatbots/{bot['id']}",
        headers=admin["headers"],
        json={"temperatura": 1.2, "system_prompt": ""},
    )
    assert atualizado.status_code == 200, atualizado.text
    assert atualizado.json()["system_prompt"] is None
    assert atualizado.json()["temperatura"] == 1.2

    # Snapshot da configuração atual.
    versao = client.post(f"/api/chatbots/{bot['id']}/versoes", headers=admin["headers"])
    assert versao.status_code == 201, versao.text
    snapshot = versao.json()
    assert snapshot["numero"] == 1
    assert snapshot["config"]["temperatura"] == 1.2
    assert snapshot["publicada"] is False

    # Muda a config e restaura o snapshot.
    client.patch(
        f"/api/chatbots/{bot['id']}",
        headers=admin["headers"],
        json={"temperatura": 0.1},
    )
    restaurado = client.post(
        f"/api/chatbots/{bot['id']}/versoes/{snapshot['id']}/restaurar",
        headers=admin["headers"],
    )
    assert restaurado.status_code == 200
    assert restaurado.json()["temperatura"] == 1.2

    publicado = client.post(
        f"/api/chatbots/{bot['id']}/versoes/{snapshot['id']}/publicar",
        headers=admin["headers"],
    )
    assert publicado.status_code == 200
    assert publicado.json()["publicada"] is True

    # Somente administradores criam versões.
    proibido = client.post(f"/api/chatbots/{bot['id']}/versoes", headers=membro["headers"])
    assert proibido.status_code == 403

    client.delete(f"/api/chatbots/{bot['id']}", headers=admin["headers"])


def test_playground_isolado_da_producao(client, admin, membro):
    """O canal PLAYGROUND não se mistura com o histórico de produção."""
    bot = _criar_bot(client, admin)

    envio = client.post(
        f"/api/chatbots/{bot['id']}/mensagens?canal=PLAYGROUND",
        headers=membro["headers"],
        json={"conteudo": "Teste efêmero no playground"},
    )
    assert envio.status_code == 200, envio.text
    dados = envio.json()
    assert dados["mensagem_usuario"]["canal"] == "PLAYGROUND"
    assert dados["resposta"]["canal"] == "PLAYGROUND"

    playground = client.get(
        f"/api/chatbots/{bot['id']}/mensagens?canal=PLAYGROUND",
        headers=membro["headers"],
    )
    assert playground.status_code == 200
    assert playground.json()["total"] == 2

    # O histórico de produção permanece vazio.
    producao = client.get(
        f"/api/chatbots/{bot['id']}/mensagens", headers=membro["headers"]
    )
    assert producao.json()["total"] == 0

    # Limpeza do playground.
    limpeza = client.delete(
        f"/api/chatbots/{bot['id']}/mensagens?canal=PLAYGROUND",
        headers=membro["headers"],
    )
    assert limpeza.status_code == 200
    assert limpeza.json()["removidas"] == 2

    restante = client.get(
        f"/api/chatbots/{bot['id']}/mensagens?canal=PLAYGROUND",
        headers=membro["headers"],
    )
    assert restante.json()["total"] == 0

    client.delete(f"/api/chatbots/{bot['id']}", headers=admin["headers"])


def test_avaliacao_humana_das_respostas(client, admin, membro):
    """Somente respostas do assistente do próprio autor (ou admin) são avaliáveis."""
    bot = _criar_bot(client, admin)
    envio = client.post(
        f"/api/chatbots/{bot['id']}/mensagens",
        headers=membro["headers"],
        json={"conteudo": "Olá, assistente"},
    )
    assert envio.status_code == 200
    dados = envio.json()
    id_usuario = dados["mensagem_usuario"]["id"]
    id_assistente = dados["resposta"]["id"]

    # A mensagem do usuário não pode ser avaliada.
    invalida_papel = client.patch(
        f"/api/chatbots/mensagens/{id_usuario}/avaliacao",
        headers=membro["headers"],
        json={"avaliacao": 1},
    )
    assert invalida_papel.status_code == 422

    # Valor fora de -1/0/1 é rejeitado pelo schema.
    invalida_valor = client.patch(
        f"/api/chatbots/mensagens/{id_assistente}/avaliacao",
        headers=membro["headers"],
        json={"avaliacao": 5},
    )
    assert invalida_valor.status_code == 422

    boa = client.patch(
        f"/api/chatbots/mensagens/{id_assistente}/avaliacao",
        headers=membro["headers"],
        json={"avaliacao": 1},
    )
    assert boa.status_code == 200
    assert boa.json()["avaliacao"] == 1

    # Outro usuário (sem ser admin) não poderia avaliar; admin pode e limpa.
    do_admin = client.patch(
        f"/api/chatbots/mensagens/{id_assistente}/avaliacao",
        headers=admin["headers"],
        json={"avaliacao": None},
    )
    assert do_admin.status_code == 200
    assert do_admin.json()["avaliacao"] is None

    client.delete(f"/api/chatbots/{bot['id']}", headers=admin["headers"])


def test_provedor_real_exige_chave():
    """O provedor OpenAI-compatível sem IA_API_KEY falha de forma clara (503)."""
    from app.core.config import get_settings
    from app.model.chatbot import Chatbot
    from app.services.ia.factory import obter_provedor
    from fastapi import HTTPException

    settings = get_settings()
    assert settings.ia_api_key == ""

    bot = Chatbot(nome="x", provedor="openai_compativel", criador_id=1)
    try:
        obter_provedor(bot)
    except HTTPException as exc:
        assert exc.status_code == 503
    else:  # pragma: no cover - só acontece se a chave estiver configurada
        raise AssertionError("esperava HTTPException 503 sem IA_API_KEY")


def test_suites_e_execucao_com_veredito(client, admin, membro):
    """Monta uma suíte, executa e confere aprovações/reprovações por cenário."""
    bot = _criar_bot(client, admin, system_prompt="Responda de forma objetiva.")

    suite_resposta = client.post(
        f"/api/avaliacao/chatbots/{bot['id']}/suites",
        headers=admin["headers"],
        json={"nome": "Regressão básica", "descricao": "Fluxos principais"},
    )
    assert suite_resposta.status_code == 201, suite_resposta.text
    suite = suite_resposta.json()
    assert suite["total_cenarios"] == 0

    # Membro não pode gerenciar suítes.
    proibido = client.post(
        f"/api/avaliacao/chatbots/{bot['id']}/suites",
        headers=membro["headers"],
        json={"nome": "Sem permissão"},
    )
    assert proibido.status_code == 403

    # Três cenários: dois devem passar com o provedor simulado e um deve falhar.
    cenarios = [
        {
            "nome": "Abertura de ticket",
            "entrada": "Preciso abrir um ticket no Jira",
            "expectativas": {"contem": ["jira"], "nao_contem": ["impossível"]},
        },
        {
            "nome": "Investigação de erro",
            "entrada": "Deu erro no serviço de pagamentos",
            "expectativas": {"contem": ["logs"], "nao_contem": ["jira"]},
        },
        {
            "nome": "Falha proposital",
            "entrada": "Tudo certo por aqui",
            "expectativas": {"contem": ["termo-que-nao-existe"]},
        },
    ]
    for cenario in cenarios:
        criado = client.post(
            f"/api/avaliacao/suites/{suite['id']}/cenarios",
            headers=admin["headers"],
            json=cenario,
        )
        assert criado.status_code == 201, criado.text

    execucao = client.post(
        f"/api/avaliacao/suites/{suite['id']}/executar", headers=membro["headers"]
    )
    assert execucao.status_code == 200, execucao.text
    dados = execucao.json()
    assert dados["status"] == "CONCLUIDA"
    assert dados["total"] == 3
    assert dados["aprovados"] == 2
    assert len(dados["resultados"]) == 3

    reprovado = next(resultado for resultado in dados["resultados"] if not resultado["aprovado"])
    assert reprovado["detalhes"]["falhas"]
    assert reprovado["resposta"]

    # Membro vê apenas as próprias execuções; admin vê todas.
    lista_membro = client.get(
        f"/api/avaliacao/suites/{suite['id']}/execucoes", headers=membro["headers"]
    )
    assert lista_membro.status_code == 200
    assert len(lista_membro.json()) == 1

    detalhe = client.get(
        f"/api/avaliacao/execucoes/{dados['id']}", headers=membro["headers"]
    )
    assert detalhe.status_code == 200
    assert len(detalhe.json()["resultados"]) == 3

    client.delete(f"/api/chatbots/{bot['id']}", headers=admin["headers"])


def test_avaliar_expectativas_unitario():
    """A verificação de expectativas é objetiva e relata cada falha."""
    from app.services.avaliacao_service import avaliar_expectativas

    aprovado, detalhes = avaliar_expectativas(
        "A resposta menciona Logs e cache",
        {"contem": ["logs", "cache"], "nao_contem": ["erro"], "minimo_caracteres": 5},
    )
    assert aprovado is True
    assert detalhes["falhas"] == []

    reprovado, detalhes = avaliar_expectativas(
        "curta", {"contem": ["ausente"], "minimo_caracteres": 100}
    )
    assert reprovado is False
    assert len(detalhes["falhas"]) == 2


def test_atividade_do_bot_registra_acoes_de_ia(client, admin, membro):
    """Cada ação no assistente vira um evento de auditoria filtrável pelo bot."""
    bot = _criar_bot(client, admin)

    client.patch(
        f"/api/chatbots/{bot['id']}",
        headers=admin["headers"],
        json={"temperatura": 0.3},
    )
    client.post(f"/api/chatbots/{bot['id']}/versoes", headers=admin["headers"])

    suite = client.post(
        f"/api/avaliacao/chatbots/{bot['id']}/suites",
        headers=admin["headers"],
        json={"nome": "Suíte de atividade"},
    ).json()
    client.post(
        f"/api/avaliacao/suites/{suite['id']}/cenarios",
        headers=admin["headers"],
        json={
            "nome": "Cenário de atividade",
            "entrada": "Preciso de ajuda com um erro",
            "expectativas": {"contem": ["logs"]},
        },
    )
    client.post(f"/api/avaliacao/suites/{suite['id']}/executar", headers=admin["headers"])

    atividade = client.get(
        f"/api/chatbots/{bot['id']}/atividade", headers=admin["headers"]
    )
    assert atividade.status_code == 200, atividade.text
    itens = atividade.json()["items"]
    acoes = {item["acao"] for item in itens}
    assert {
        "criar",
        "atualizar",
        "criar_versao",
        "criar_suite",
        "criar_cenario",
        "executar_suite",
    } <= acoes
    # Todos os eventos da página pertencem ao bot consultado.
    assert all(item["chatbot_id"] == bot["id"] for item in itens)
    # O evento de execução guarda o placar no JSON de detalhes.
    execucao = next(item for item in itens if item["acao"] == "executar_suite")
    assert "aprovados" in execucao["detalhes"]

    # A trilha do bot é restrita a administradores.
    proibido = client.get(
        f"/api/chatbots/{bot['id']}/atividade", headers=membro["headers"]
    )
    assert proibido.status_code == 403

    client.delete(f"/api/chatbots/{bot['id']}", headers=admin["headers"])
