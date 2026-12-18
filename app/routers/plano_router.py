"""Router de planos comerciais.

Expõe a listagem de planos para usuários autenticados e o CRUD administrativo
restrito a administradores internos da Focus.

Endpoints expostos (prefixo ``/api/planos``):
- ``GET /``               -> lista planos;
- ``POST /``              -> cria plano (Focus ADMIN);
- ``PATCH /{plano_id}``   -> atualiza plano (Focus ADMIN).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_focus_admin
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.assinatura_schema import PlanoCreate, PlanoResponse, PlanoUpdate
from app.services import assinatura_service

router = APIRouter(prefix="/api/planos", tags=["Planos"])


@router.get("/", response_model=list[PlanoResponse])
def listar_planos(
    ativo: bool | None = True,
    incluir_internos: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Lista os planos disponíveis (requer usuário autenticado).

    O plano interno da Focus só é exposto quando um administrador interno
    pede explicitamente (``incluir_internos=true``).
    """
    pode_ver_internos = (
        usuario.perfil == "ADMIN" and (usuario.tipo_acesso or "FOCUS") == "FOCUS"
    )
    return assinatura_service.listar_planos(
        db,
        ativo=ativo,
        incluir_internos=incluir_internos and pode_ver_internos,
    )


@router.post("/", response_model=PlanoResponse, status_code=status.HTTP_201_CREATED)
def criar_plano(
    dados: PlanoCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Cria um plano comercial (somente Focus ADMIN)."""
    return assinatura_service.criar_plano(db, dados)


@router.patch("/{plano_id}", response_model=PlanoResponse)
def atualizar_plano(
    plano_id: int,
    dados: PlanoUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Atualiza um plano comercial (somente Focus ADMIN)."""
    plano = assinatura_service.obter_plano(db, plano_id)
    if not plano:
        raise HTTPException(status_code=404, detail="Plano não encontrado")
    return assinatura_service.atualizar_plano(
        db, plano, dados.model_dump(exclude_unset=True)
    )
