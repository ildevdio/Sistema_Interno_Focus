"""Router de solicitações de entrada (visão dos administradores).

Endpoints expostos (prefixo ``/api/solicitacoes-entrada``):
- ``GET /``                 -> lista solicitações da própria empresa;
- ``PATCH /{id}``           -> aprova ou recusa uma solicitação.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_perfis
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.common import Page
from app.schemas.solicitacao_entrada_schema import (
    SolicitacaoDecisao,
    SolicitacaoResponse,
)
from app.services import solicitacao_entrada_service

router = APIRouter(
    prefix="/api/solicitacoes-entrada", tags=["Solicitações de entrada"]
)


@router.get("/", response_model=Page[SolicitacaoResponse])
def listar_solicitacoes(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status_solicitacao: str | None = Query("PENDENTE", alias="status"),
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Lista as solicitações da empresa do administrador autenticado."""
    return solicitacao_entrada_service.listar_solicitacoes(
        db,
        ator.empresa_id,
        status_solicitacao=status_solicitacao,
        skip=skip,
        limit=limit,
    )


@router.patch("/{solicitacao_id}", response_model=SolicitacaoResponse)
def decidir_solicitacao(
    solicitacao_id: int,
    dados: SolicitacaoDecisao,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Aprova (vincula o usuário) ou recusa uma solicitação da própria empresa."""
    solicitacao = solicitacao_entrada_service.decidir_solicitacao(
        db, ator.empresa_id, solicitacao_id, dados.status, ator
    )
    return solicitacao_entrada_service.serializar(solicitacao)
