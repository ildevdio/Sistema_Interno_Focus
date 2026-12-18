"""Router de assinaturas (base comercial).

Permite que qualquer usuário consulte a assinatura da própria empresa,
que administradores da empresa solicitem um plano e que administradores
internos da Focus gerenciem a assinatura de qualquer empresa.

Endpoints expostos (prefixo ``/api/assinatura``):
- ``GET /minha``                 -> assinatura da empresa do usuário;
- ``POST /assinar``              -> solicita plano (ADMIN da empresa);
- ``GET /empresa/{empresa_id}``  -> assinatura de uma empresa (Focus ADMIN);
- ``PATCH /empresa/{empresa_id}``-> ajusta plano/status/datas (Focus ADMIN).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import ensure_vinculado, get_current_user, require_focus_admin, require_perfis
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.assinatura_schema import (
    AssinaturaAdminUpdate,
    AssinaturaResponse,
    AssinarRequest,
)
from app.services import assinatura_service, empresa_service

router = APIRouter(prefix="/api/assinatura", tags=["Assinatura"])


@router.get("/minha", response_model=AssinaturaResponse)
def minha_assinatura(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Retorna a assinatura (plano, status, trial e uso) da empresa do usuário."""
    ensure_vinculado(usuario)
    assinatura = assinatura_service.garantir_assinatura(db, usuario.empresa_id)
    return assinatura_service.serializar_assinatura(db, assinatura)


@router.post("/assinar", response_model=AssinaturaResponse)
def assinar_plano(
    dados: AssinarRequest,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Solicita a contratação/upgrade de um plano para a própria empresa.

    O pedido fica com status ``PENDENTE`` até a confirmação do pagamento
    (gateway será integrado em uma próxima fatia).
    """
    if ator.empresa_id is None:
        raise HTTPException(status_code=400, detail="Usuário sem empresa vinculada")
    assinatura = assinatura_service.solicitar_plano(db, ator.empresa_id, dados.plano_id)
    return assinatura_service.serializar_assinatura(db, assinatura)


@router.get("/empresa/{empresa_id}", response_model=AssinaturaResponse)
def obter_assinatura_empresa(
    empresa_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Consulta a assinatura de uma empresa (somente Focus ADMIN)."""
    if not empresa_service.obter_empresa(db, empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    assinatura = assinatura_service.garantir_assinatura(db, empresa_id)
    return assinatura_service.serializar_assinatura(db, assinatura)


@router.patch("/empresa/{empresa_id}", response_model=AssinaturaResponse)
def atualizar_assinatura_empresa(
    empresa_id: int,
    dados: AssinaturaAdminUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Ajusta plano, status e datas da assinatura de uma empresa (Focus ADMIN)."""
    if not empresa_service.obter_empresa(db, empresa_id):
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    assinatura = assinatura_service.atualizar_assinatura_admin(
        db, empresa_id, dados.model_dump(exclude_unset=True)
    )
    return assinatura_service.serializar_assinatura(db, assinatura)
