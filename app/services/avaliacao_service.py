"""Serviço do ambiente de avaliação de assistentes de IA.

Permite montar suítes de cenários de teste com expectativas objetivas,
executá-las contra a configuração atual do chatbot (sem gravar nada no
histórico normal de conversas) e consultar o histórico de execuções.
"""

import time
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.model.avaliacao import ExecucaoAvaliacao, ResultadoCenario, TestCenario, TestSuite
from app.model.chatbot import Chatbot
from app.model.usuario import Usuario
from app.schemas.avaliacao_schema import TestCenarioCreate, TestSuiteCreate
from app.services.ia.base import MensagemIA
from app.services.ia.factory import montar_configuracao, obter_provedor

# Limite de cenários por execução para manter a chamada HTTP previsível.
MAX_CENARIOS_POR_EXECUCAO = 50


def _obter_chatbot(db: Session, chatbot_id: int) -> Chatbot:
    """Busca o chatbot ou devolve 404."""
    chatbot = db.get(Chatbot, chatbot_id)
    if not chatbot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chatbot não encontrado"
        )
    return chatbot


def obter_suite(db: Session, suite_id: int) -> TestSuite | None:
    """Busca uma suíte de testes pelo ID."""
    return db.get(TestSuite, suite_id)


def listar_suites(db: Session, chatbot_id: int) -> list[TestSuite]:
    """Lista as suítes de um chatbot em ordem alfabética."""
    return (
        db.query(TestSuite)
        .options(joinedload(TestSuite.cenarios))
        .filter(TestSuite.chatbot_id == chatbot_id)
        .order_by(TestSuite.nome)
        .all()
    )


def criar_suite(
    db: Session,
    chatbot_id: int,
    dados: TestSuiteCreate,
    usuario: Usuario,
) -> TestSuite:
    """Cria uma suíte de testes vinculada ao chatbot."""
    chatbot = _obter_chatbot(db, chatbot_id)
    suite = TestSuite(
        chatbot_id=chatbot.id,
        nome=dados.nome,
        descricao=dados.descricao,
        criador_id=usuario.id,
    )
    db.add(suite)
    db.commit()
    db.refresh(suite)
    return suite


def atualizar_suite(db: Session, suite: TestSuite, dados: dict) -> TestSuite:
    """Aplica os campos recebidos na suíte e persiste."""
    for campo, valor in dados.items():
        setattr(suite, campo, valor)
    db.commit()
    db.refresh(suite)
    return suite


def deletar_suite(db: Session, suite: TestSuite) -> None:
    """Remove a suíte (cenários e execuções caem em cascata)."""
    db.delete(suite)
    db.commit()


def obter_cenario(db: Session, cenario_id: int) -> TestCenario | None:
    """Busca um cenário de teste pelo ID."""
    return db.get(TestCenario, cenario_id)


def criar_cenario(db: Session, suite: TestSuite, dados: TestCenarioCreate) -> TestCenario:
    """Adiciona um cenário à suíte, com expectativas serializadas em JSON."""
    cenario = TestCenario(
        suite_id=suite.id,
        nome=dados.nome,
        entrada=dados.entrada,
        expectativas=dados.expectativas.model_dump(),
    )
    db.add(cenario)
    db.commit()
    db.refresh(cenario)
    return cenario


def atualizar_cenario(db: Session, cenario: TestCenario, dados: dict) -> TestCenario:
    """Aplica os campos recebidos no cenário e persiste."""
    if "expectativas" in dados and dados["expectativas"] is not None:
        expectativas = dados["expectativas"]
        dados["expectativas"] = (
            expectativas.model_dump() if hasattr(expectativas, "model_dump") else expectativas
        )
    for campo, valor in dados.items():
        setattr(cenario, campo, valor)
    db.commit()
    db.refresh(cenario)
    return cenario


def deletar_cenario(db: Session, cenario: TestCenario) -> None:
    """Remove o cenário da suíte."""
    db.delete(cenario)
    db.commit()


def avaliar_expectativas(resposta: str, expectativas: dict) -> tuple[bool, dict]:
    """Verifica uma resposta contra as expectativas de um cenário.

    Regras suportadas:
    - ``contem``: todos os termos devem aparecer (sem diferenciar caixa);
    - ``nao_contem``: nenhum dos termos pode aparecer;
    - ``minimo_caracteres``: tamanho mínimo da resposta.

    Args:
        resposta: Texto gerado pelo assistente.
        expectativas: Dicionário com os critérios acima (todos opcionais).

    Returns:
        Tupla ``(aprovado, detalhes)``, onde ``detalhes["falhas"]`` lista os
        critérios que não foram atendidos.
    """
    texto = (resposta or "").lower()
    falhas: list[str] = []

    for termo in expectativas.get("contem", []) or []:
        if str(termo).lower() not in texto:
            falhas.append(f"não contém: {termo}")

    for termo in expectativas.get("nao_contem", []) or []:
        if str(termo).lower() in texto:
            falhas.append(f"contém o termo proibido: {termo}")

    minimo = int(expectativas.get("minimo_caracteres", 0) or 0)
    if len(resposta or "") < minimo:
        falhas.append(f"resposta com menos de {minimo} caracteres")

    return (not falhas, {"falhas": falhas})


def executar_suite(db: Session, suite: TestSuite, usuario: Usuario) -> ExecucaoAvaliacao:
    """Executa todos os cenários da suíte contra a configuração atual do bot.

    Cada cenário é avaliado de forma independente: uma falha do provedor em um
    cenário é registrada no resultado e não interrompe os demais.

    Args:
        db: Sessão do SQLAlchemy.
        suite: Suíte carregada (com chatbot e cenários).
        usuario: Usuário que disparou a execução.

    Returns:
        A execução concluída, com os resultados por cenário.

    Raises:
        HTTPException: 422 quando a suíte não tem cenários ou excede o limite;
            503 quando o provedor real não está configurado.
    """
    cenarios = list(suite.cenarios)
    if not cenarios:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A suíte não possui cenários para executar",
        )
    if len(cenarios) > MAX_CENARIOS_POR_EXECUCAO:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"A suíte excede o limite de {MAX_CENARIOS_POR_EXECUCAO} cenários por execução",
        )

    chatbot = suite.chatbot
    # Falhas de configuração do provedor (503) devem abortar antes de gravar.
    provedor = obter_provedor(chatbot)
    configuracao = montar_configuracao(chatbot)

    execucao = ExecucaoAvaliacao(
        suite_id=suite.id,
        chatbot_id=chatbot.id,
        versao_bot=chatbot.versao,
        status="EXECUTANDO",
        total=len(cenarios),
        aprovados=0,
        criador_id=usuario.id,
    )
    db.add(execucao)
    db.flush()

    aprovados = 0
    for cenario in cenarios:
        mensagens: list[MensagemIA] = []
        if chatbot.system_prompt:
            mensagens.append(MensagemIA(papel="system", conteudo=chatbot.system_prompt))
        mensagens.append(MensagemIA(papel="user", conteudo=cenario.entrada))

        inicio = time.perf_counter()
        try:
            resposta_ia = provedor.gerar(mensagens, configuracao)
        except HTTPException as exc:
            resposta_texto = ""
            aprovado = False
            detalhes = {"falhas": [f"erro do provedor: {exc.detail}"]}
            latencia_ms = int((time.perf_counter() - inicio) * 1000)
        else:
            resposta_texto = resposta_ia.conteudo
            aprovado, detalhes = avaliar_expectativas(
                resposta_texto, cenario.expectativas or {}
            )
            latencia_ms = resposta_ia.latencia_ms or int(
                (time.perf_counter() - inicio) * 1000
            )

        aprovados += 1 if aprovado else 0
        db.add(
            ResultadoCenario(
                execucao_id=execucao.id,
                cenario_id=cenario.id,
                entrada=cenario.entrada,
                resposta=resposta_texto,
                aprovado=aprovado,
                detalhes=detalhes,
                latencia_ms=latencia_ms,
            )
        )

    execucao.status = "CONCLUIDA"
    execucao.aprovados = aprovados
    execucao.finalizada_em = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execucao)
    return execucao


def listar_execucoes(db: Session, suite: TestSuite, usuario: Usuario):
    """Lista as execuções da suíte (membros veem apenas as próprias)."""
    query = db.query(ExecucaoAvaliacao).filter(ExecucaoAvaliacao.suite_id == suite.id)
    if usuario.perfil != "ADMIN":
        query = query.filter(ExecucaoAvaliacao.criador_id == usuario.id)
    return query.order_by(ExecucaoAvaliacao.criada_em.desc()).all()


def obter_execucao(
    db: Session, execucao_id: int, usuario: Usuario
) -> ExecucaoAvaliacao:
    """Busca uma execução com seus resultados, respeitando o autor ou admin."""
    execucao = (
        db.query(ExecucaoAvaliacao)
        .options(joinedload(ExecucaoAvaliacao.resultados))
        .filter(ExecucaoAvaliacao.id == execucao_id)
        .first()
    )
    if not execucao:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Execução não encontrada"
        )
    if usuario.perfil != "ADMIN" and execucao.criador_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar esta execução",
        )
    return execucao
