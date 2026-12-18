"""Router de empresas (workspaces).

Expõe a consulta da própria empresa, além do CRUD administrativo restrito a
administradores internos da Focus.

Endpoints expostos (prefixo ``/api/empresas``):
- ``GET /minha``         -> empresa do usuário autenticado;
- ``GET /``             -> listagem paginada (Focus ADMIN);
- ``GET /{empresa_id}`` -> consulta (Focus ADMIN);
- ``POST /``            -> criação (Focus ADMIN);
- ``PATCH /{empresa_id}`` -> atualização (Focus ADMIN);
- ``DELETE /{empresa_id}`` -> exclusão protegida (Focus ADMIN).
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import ensure_vinculado, get_current_user, require_focus_admin
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.common import Mensagem, Page
from app.schemas.empresa_schema import EmpresaCreate, EmpresaResponse, EmpresaUpdate
from app.services import empresa_service

router = APIRouter(prefix="/api/empresas", tags=["Empresas"])


@router.get("/minha", response_model=EmpresaResponse)
def minha_empresa(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Retorna a empresa do usuário autenticado."""
    ensure_vinculado(usuario)
    empresa = empresa_service.obter_empresa(db, usuario.empresa_id)
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    return empresa


@router.get("/", response_model=Page[EmpresaResponse])
def listar_empresas(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    busca: str | None = None,
    ativo: bool | None = None,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Lista as empresas cadastradas (somente Focus ADMIN)."""
    return empresa_service.listar_empresas(
        db, skip=skip, limit=limit, busca=busca, ativo=ativo
    )


@router.get("/{empresa_id}", response_model=EmpresaResponse)
def obter_empresa(
    empresa_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Consulta uma empresa pelo identificador (somente Focus ADMIN)."""
    empresa = empresa_service.obter_empresa(db, empresa_id)
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    return empresa


@router.post("/", response_model=EmpresaResponse, status_code=201)
def criar_empresa(
    dados: EmpresaCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Cria uma nova empresa/workspace (somente Focus ADMIN)."""
    return empresa_service.criar_empresa(db, dados)


@router.patch("/{empresa_id}", response_model=EmpresaResponse)
def atualizar_empresa(
    empresa_id: int,
    dados: EmpresaUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Atualiza os dados cadastrais de uma empresa (somente Focus ADMIN)."""
    empresa = empresa_service.obter_empresa(db, empresa_id)
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    return empresa_service.atualizar_empresa(
        db, empresa, dados.model_dump(exclude_unset=True)
    )


@router.delete("/{empresa_id}", response_model=Mensagem)
def deletar_empresa(
    empresa_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_focus_admin),
):
    """Exclui uma empresa sem usuários vinculados (somente Focus ADMIN)."""
    empresa = empresa_service.obter_empresa(db, empresa_id)
    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")
    empresa_service.deletar_empresa(db, empresa)
    return Mensagem(mensagem="Empresa excluída com sucesso")
