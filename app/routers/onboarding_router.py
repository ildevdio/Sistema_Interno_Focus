"""Router de onboarding de contas sem empresa.

Usado logo após o cadastro (ou no login) de um usuário ainda sem empresa:
- solicitar entrada em uma empresa pelo código (convite);
- criar o próprio workspace.

Endpoints expostos (prefixo ``/api/onboarding``):
- ``POST /solicitar-entrada`` -> pedido enviado aos administradores;
- ``POST /criar-workspace``   -> cria a empresa e vincula o usuário como admin.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.empresa_schema import EmpresaCreate, EmpresaResponse
from app.schemas.solicitacao_entrada_schema import (
    SolicitacaoCreate,
    SolicitacaoResponse,
)
from app.services import empresa_service, solicitacao_entrada_service

router = APIRouter(prefix="/api/onboarding", tags=["Onboarding"])


@router.post(
    "/solicitar-entrada",
    response_model=SolicitacaoResponse,
    status_code=status.HTTP_201_CREATED,
)
def solicitar_entrada(
    dados: SolicitacaoCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Envia um pedido de entrada na empresa do código informado.

    A solicitação chega aos administradores da empresa, que aprovam ou recusam.
    Autenticação: obrigatória (usuário ainda sem empresa).
    """
    solicitacao = solicitacao_entrada_service.solicitar_entrada(db, usuario, dados)
    return solicitacao_entrada_service.serializar(solicitacao)


@router.post(
    "/criar-workspace",
    response_model=EmpresaResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_workspace(
    dados: EmpresaCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Cria uma empresa e vincula o usuário como administrador dela.

    A empresa começa com o trial de 14 dias. Autenticação: obrigatória
    (usuário ainda sem empresa).
    """
    if usuario.empresa_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sua conta já está vinculada a uma empresa",
        )

    empresa = empresa_service.criar_empresa(db, dados)

    usuario.empresa_id = empresa.id
    usuario.perfil = "ADMIN"
    usuario.tipo_acesso = "CLIENTE"
    usuario.modulos_permitidos = None
    db.commit()
    db.refresh(empresa)
    return empresa
