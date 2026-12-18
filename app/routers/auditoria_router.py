"""Router de auditoria (trilha básica)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_modulo
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.auditoria_schema import AuditoriaResponse
from app.schemas.common import Page
from app.services import auditoria_service

router = APIRouter(prefix="/api/auditoria", tags=["Auditoria"])


@router.get("/", response_model=Page[AuditoriaResponse])
def listar_auditorias(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    usuario_id: int | None = None,
    chatbot_id: int | None = None,
    entidade: str | None = None,
    acao: str | None = None,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("audit")),
):
    pagina = auditoria_service.listar_auditorias(
        db,
        skip=skip,
        limit=limit,
        usuario_id=usuario_id,
        chatbot_id=chatbot_id,
        entidade=entidade,
        acao=acao,
    )
    itens = [auditoria_service.serializar_auditoria(reg) for reg in pagina.items]
    return Page(items=itens, total=pagina.total, skip=pagina.skip, limit=pagina.limit)
