"""Router do ambiente de avaliação de assistentes de IA.

Expõe suítes de teste, cenários, execução e histórico. A gestão (criar,
editar, remover) é restrita a administradores; qualquer usuário autenticado
pode executar suítes e consultar as execuções que ele próprio disparou.

Todas as ações relevantes são registradas na trilha de auditoria vinculadas
ao chatbot correspondente.

Prefixo: ``/api/avaliacao``.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_perfis
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.avaliacao_schema import (
    ExecucaoAvaliacaoResumo,
    ExecucaoAvaliacaoResponse,
    TestCenarioCreate,
    TestCenarioResponse,
    TestCenarioUpdate,
    TestSuiteCreate,
    TestSuiteResponse,
    TestSuiteUpdate,
)
from app.schemas.common import Mensagem
from app.services import auditoria_service, avaliacao_service

# Prefixo e tag OpenAPI das rotas de avaliação.
router = APIRouter(prefix="/api/avaliacao", tags=["Avaliação de IA"])


def _registrar_atividade(
    db: Session,
    request: Request,
    usuario: Usuario,
    *,
    acao: str,
    entidade: str,
    entidade_id: int | None = None,
    chatbot_id: int | None = None,
    detalhes: dict | None = None,
) -> None:
    """Registra um evento de avaliação na auditoria sem quebrar a ação principal."""
    auditoria_service.registrar_evento(
        db,
        usuario_id=usuario.id,
        ip=request.client.host if request.client else None,
        acao=acao,
        entidade=entidade,
        entidade_id=entidade_id,
        chatbot_id=chatbot_id,
        detalhes=detalhes,
    )


@router.get("/chatbots/{chatbot_id}/suites", response_model=list[TestSuiteResponse])
def listar_suites(
    chatbot_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(get_current_user),
):
    """Lista as suítes de teste do chatbot com a contagem de cenários.

    Autenticação: qualquer usuário autenticado.
    """
    return avaliacao_service.listar_suites(db, chatbot_id)


@router.post(
    "/chatbots/{chatbot_id}/suites",
    response_model=TestSuiteResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_suite(
    chatbot_id: int,
    dados: TestSuiteCreate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria uma suíte de testes para o chatbot.

    Autenticação/permissão: exige perfil ADMIN.
    """
    suite = avaliacao_service.criar_suite(db, chatbot_id, dados, usuario)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="criar_suite",
        entidade="test_suite",
        entidade_id=suite.id,
        chatbot_id=chatbot_id,
        detalhes={"nome": suite.nome},
    )
    return suite


@router.patch("/suites/{suite_id}", response_model=TestSuiteResponse)
def atualizar_suite(
    suite_id: int,
    dados: TestSuiteUpdate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza nome/descrição de uma suíte (ADMIN)."""
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    payload = dados.model_dump(exclude_unset=True)
    atualizada = avaliacao_service.atualizar_suite(db, suite, payload)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="atualizar_suite",
        entidade="test_suite",
        entidade_id=atualizada.id,
        chatbot_id=atualizada.chatbot_id,
        detalhes={"campos": sorted(payload.keys())},
    )
    return atualizada


@router.delete("/suites/{suite_id}", response_model=Mensagem)
def deletar_suite(
    suite_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Remove a suíte e seus cenários/execuções (ADMIN)."""
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    chatbot_id = suite.chatbot_id
    nome = suite.nome
    avaliacao_service.deletar_suite(db, suite)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="excluir_suite",
        entidade="test_suite",
        entidade_id=suite_id,
        chatbot_id=chatbot_id,
        detalhes={"nome": nome},
    )
    return Mensagem(mensagem="Suíte excluída com sucesso")


@router.get("/suites/{suite_id}/cenarios", response_model=list[TestCenarioResponse])
def listar_cenarios(
    suite_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(get_current_user),
):
    """Lista os cenários da suíte em ordem de criação."""
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    return sorted(suite.cenarios, key=lambda cenario: cenario.id)


@router.post(
    "/suites/{suite_id}/cenarios",
    response_model=TestCenarioResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_cenario(
    suite_id: int,
    dados: TestCenarioCreate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Adiciona um cenário com expectativas objetivas à suíte (ADMIN)."""
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    cenario = avaliacao_service.criar_cenario(db, suite, dados)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="criar_cenario",
        entidade="test_cenario",
        entidade_id=cenario.id,
        chatbot_id=suite.chatbot_id,
        detalhes={"suite_id": suite.id, "nome": cenario.nome},
    )
    return cenario


@router.patch("/cenarios/{cenario_id}", response_model=TestCenarioResponse)
def atualizar_cenario(
    cenario_id: int,
    dados: TestCenarioUpdate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente um cenário (ADMIN)."""
    cenario = avaliacao_service.obter_cenario(db, cenario_id)
    if not cenario:
        raise HTTPException(status_code=404, detail="Cenário não encontrado")
    payload = dados.model_dump(exclude_unset=True)
    atualizado = avaliacao_service.atualizar_cenario(db, cenario, payload)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="atualizar_cenario",
        entidade="test_cenario",
        entidade_id=atualizado.id,
        chatbot_id=atualizado.suite.chatbot_id,
        detalhes={"campos": sorted(payload.keys())},
    )
    return atualizado


@router.delete("/cenarios/{cenario_id}", response_model=Mensagem)
def deletar_cenario(
    cenario_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Remove um cenário da suíte (ADMIN)."""
    cenario = avaliacao_service.obter_cenario(db, cenario_id)
    if not cenario:
        raise HTTPException(status_code=404, detail="Cenário não encontrado")
    chatbot_id = cenario.suite.chatbot_id
    nome = cenario.nome
    avaliacao_service.deletar_cenario(db, cenario)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="excluir_cenario",
        entidade="test_cenario",
        entidade_id=cenario_id,
        chatbot_id=chatbot_id,
        detalhes={"nome": nome},
    )
    return Mensagem(mensagem="Cenário excluído com sucesso")


@router.post("/suites/{suite_id}/executar", response_model=ExecucaoAvaliacaoResponse)
def executar_suite(
    suite_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Executa todos os cenários da suíte contra a configuração atual do bot.

    Autenticação: obrigatória.
    Retorno: execução concluída com o resultado de cada cenário.
    """
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    execucao = avaliacao_service.executar_suite(db, suite, usuario)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="executar_suite",
        entidade="execucao_avaliacao",
        entidade_id=execucao.id,
        chatbot_id=suite.chatbot_id,
        detalhes={
            "suite_id": suite.id,
            "aprovados": execucao.aprovados,
            "total": execucao.total,
        },
    )
    return execucao


@router.get(
    "/suites/{suite_id}/execucoes",
    response_model=list[ExecucaoAvaliacaoResumo],
)
def listar_execucoes(
    suite_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Lista as execuções da suíte (membros veem apenas as próprias)."""
    suite = avaliacao_service.obter_suite(db, suite_id)
    if not suite:
        raise HTTPException(status_code=404, detail="Suíte não encontrada")
    return avaliacao_service.listar_execucoes(db, suite, usuario)


@router.get("/execucoes/{execucao_id}", response_model=ExecucaoAvaliacaoResponse)
def obter_execucao(
    execucao_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Detalha uma execução com os resultados por cenário (autor ou ADMIN)."""
    return avaliacao_service.obter_execucao(db, execucao_id, usuario)
