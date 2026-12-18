"""Router da configuração de Sessões do backlog.

Expõe CRUD de tipos de item, etapas do kanban, campos extras e sessões
nomeadas. Tipos/etapas/campos exigem ADMIN para escrita; sessões podem ser
gerenciadas por qualquer usuário com o módulo de backlog.

Prefixo: ``/api/backlog-config``.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import require_modulo, require_perfis
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.backlog_config_schema import (
    BacklogCampoCreate,
    BacklogCampoResponse,
    BacklogCampoUpdate,
    BacklogEtapaCreate,
    BacklogEtapaResponse,
    BacklogEtapaUpdate,
    BacklogSessaoCreate,
    BacklogSessaoResponse,
    BacklogSessaoUpdate,
    BacklogTipoCreate,
    BacklogTipoResponse,
    BacklogTipoUpdate,
)
from app.schemas.common import Mensagem
from app.services import backlog_config_service

router = APIRouter(prefix="/api/backlog-config", tags=["Sessões - Configuração"])


# ---- Tipos de item ----


@router.get("/tipos", response_model=list[BacklogTipoResponse])
def listar_tipos(
    ativo: bool | None = Query(None),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Lista os tipos de item configurados."""
    return backlog_config_service.listar_tipos(db, ativo=ativo)


@router.post("/tipos", response_model=BacklogTipoResponse, status_code=status.HTTP_201_CREATED)
def criar_tipo(
    dados: BacklogTipoCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria um tipo de item (ADMIN)."""
    return backlog_config_service.criar_tipo(db, dados)


@router.patch("/tipos/{tipo_id}", response_model=BacklogTipoResponse)
def atualizar_tipo(
    tipo_id: int,
    dados: BacklogTipoUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente um tipo de item (ADMIN)."""
    return backlog_config_service.atualizar_tipo(
        db, tipo_id, dados.model_dump(exclude_unset=True)
    )


@router.delete("/tipos/{tipo_id}", response_model=Mensagem)
def deletar_tipo(
    tipo_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Remove um tipo de item (ADMIN)."""
    backlog_config_service.deletar_tipo(db, tipo_id)
    return Mensagem(mensagem="Tipo removido com sucesso")


# ---- Etapas do kanban ----


@router.get("/etapas", response_model=list[BacklogEtapaResponse])
def listar_etapas(
    ativo: bool | None = Query(None),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Lista as etapas (colunas) do kanban."""
    return backlog_config_service.listar_etapas(db, ativo=ativo)


@router.post(
    "/etapas", response_model=BacklogEtapaResponse, status_code=status.HTTP_201_CREATED
)
def criar_etapa(
    dados: BacklogEtapaCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria uma etapa do kanban (ADMIN)."""
    return backlog_config_service.criar_etapa(db, dados)


@router.patch("/etapas/{etapa_id}", response_model=BacklogEtapaResponse)
def atualizar_etapa(
    etapa_id: int,
    dados: BacklogEtapaUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente uma etapa (ADMIN)."""
    return backlog_config_service.atualizar_etapa(
        db, etapa_id, dados.model_dump(exclude_unset=True)
    )


@router.delete("/etapas/{etapa_id}", response_model=Mensagem)
def deletar_etapa(
    etapa_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Remove uma etapa (ADMIN)."""
    backlog_config_service.deletar_etapa(db, etapa_id)
    return Mensagem(mensagem="Etapa removida com sucesso")


# ---- Campos extras ----


@router.get("/campos", response_model=list[BacklogCampoResponse])
def listar_campos(
    ativo: bool | None = Query(None),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Lista os campos extras do formulário de item."""
    return backlog_config_service.listar_campos(db, ativo=ativo)


@router.post(
    "/campos", response_model=BacklogCampoResponse, status_code=status.HTTP_201_CREATED
)
def criar_campo(
    dados: BacklogCampoCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria um campo extra (ADMIN)."""
    return backlog_config_service.criar_campo(db, dados)


@router.patch("/campos/{campo_id}", response_model=BacklogCampoResponse)
def atualizar_campo(
    campo_id: int,
    dados: BacklogCampoUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente um campo extra (ADMIN)."""
    return backlog_config_service.atualizar_campo(
        db, campo_id, dados.model_dump(exclude_unset=True)
    )


@router.delete("/campos/{campo_id}", response_model=Mensagem)
def deletar_campo(
    campo_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Remove um campo extra (ADMIN)."""
    backlog_config_service.deletar_campo(db, campo_id)
    return Mensagem(mensagem="Campo removido com sucesso")


# ---- Sessões kanban ----


@router.get("/sessoes", response_model=list[BacklogSessaoResponse])
def listar_sessoes(
    ativa: bool | None = Query(None),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Lista as sessões kanban (abas) da empresa."""
    return backlog_config_service.listar_sessoes(db, ativa=ativa)


@router.post(
    "/sessoes", response_model=BacklogSessaoResponse, status_code=status.HTTP_201_CREATED
)
def criar_sessao(
    dados: BacklogSessaoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_modulo("backlogs")),
):
    """Cria uma sessão kanban nomeada (qualquer usuário com o módulo)."""
    return backlog_config_service.criar_sessao(db, dados, usuario.id)


@router.patch("/sessoes/{sessao_id}", response_model=BacklogSessaoResponse)
def atualizar_sessao(
    sessao_id: int,
    dados: BacklogSessaoUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Atualiza parcialmente uma sessão kanban."""
    return backlog_config_service.atualizar_sessao(
        db, sessao_id, dados.model_dump(exclude_unset=True)
    )


@router.delete("/sessoes/{sessao_id}", response_model=Mensagem)
def deletar_sessao(
    sessao_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Remove uma sessão; os itens voltam para a aba "Geral"."""
    backlog_config_service.deletar_sessao(db, sessao_id)
    return Mensagem(mensagem="Sessão removida com sucesso")
