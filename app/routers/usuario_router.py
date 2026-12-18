"""Router de usuários.

Gerencia o cadastro e a administração de usuários, além das rotas de
autoatendimento do próprio usuário (consultar/atualizar o próprio perfil).
Operações de escrita administrativa e listagem exigem perfil ADMIN.

Endpoints expostos (prefixo ``/api/usuarios``):
- ``POST /``                    -> cria usuário (ADMIN);
- ``GET /``                     -> listagem paginada (ADMIN);
- ``GET /me``                   -> dados do usuário autenticado;
- ``PATCH /me``                 -> atualiza o próprio perfil;
- ``GET /{usuario_id}``         -> consulta usuário (dono ou ADMIN);
- ``PATCH /{usuario_id}``       -> atualiza usuário (ADMIN);
- ``POST /{usuario_id}/desativar`` -> desativa usuário (ADMIN);
- ``POST /{usuario_id}/ativar``    -> reativa usuário (ADMIN);
- ``DELETE /{usuario_id}``      -> desativa usuário (ADMIN).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import (
    ensure_empresa_visivel,
    ensure_owner_or_admin,
    get_current_user,
    require_perfis,
)
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.common import Mensagem, Page
from app.schemas.usuario_schema import (
    ConviteCreate,
    ConviteResponse,
    UsuarioCreate,
    UsuarioResponse,
    UsuarioSelfUpdate,
    UsuarioUpdate,
)
from app.services import auditoria_service, auth_service, usuario_service

# Prefixo e tag OpenAPI das rotas de usuários.
router = APIRouter(prefix="/api/usuarios", tags=["Usuários"])


@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def criar_usuario(
    usuario: UsuarioCreate,
    request: Request,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria um novo usuário.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``UsuarioResponse`` criado (HTTP 201).
    """

    if ator.tipo_acesso != "FOCUS":
        # Administrador de cliente so cria usuarios na propria empresa e
        # nunca com acesso interno Focus.
        usuario.tipo_acesso = "CLIENTE"
        usuario.empresa_id = ator.empresa_id
        usuario.modulos_permitidos = None

    novo = usuario_service.criar_usuario(db=db, usuario=usuario)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=ator.id,
        acao="criar",
        entidade="usuario",
        entidade_id=novo.id,
        detalhes={"email": novo.email, "perfil": novo.perfil, "tipo_acesso": novo.tipo_acesso},
        ip=request.client.host if request.client else None,
    )
    return novo


@router.post("/convite", response_model=ConviteResponse, status_code=status.HTTP_201_CREATED)
def convidar_usuario(
    dados: ConviteCreate,
    request: Request,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Convida um usuário: cria a conta e envia o link para definir a senha.

    Autenticação/permissão: exige perfil ADMIN. Administradores de cliente
    só convidam para a própria empresa e com acesso Cliente.
    """
    if ator.tipo_acesso != "FOCUS":
        dados.tipo_acesso = "CLIENTE"
        dados.empresa_id = ator.empresa_id
        dados.modulos_permitidos = None

    convidado, enviado, link = auth_service.convidar_usuario(db, dados)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=ator.id,
        acao="convidar",
        entidade="usuario",
        entidade_id=convidado.id,
        detalhes={"email": convidado.email, "tipo_acesso": convidado.tipo_acesso},
        ip=request.client.host if request.client else None,
    )

    resposta = ConviteResponse(usuario=convidado, email_enviado=enviado)
    if get_settings().environment != "production":
        resposta.link = link
    return resposta


@router.get("/", response_model=Page[UsuarioResponse])
def listar_usuarios(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    busca: str | None = None,
    ativo: bool | None = None,
    setor_id: int | None = None,
    empresa_id: int | None = None,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Lista usuários com paginação e filtros.

    ``skip``/``limit`` controlam a paginação (máximo de 500 por página).
    Filtros disponíveis: busca textual, ``ativo`` e ``setor_id``.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``Page[UsuarioResponse]``.
    """
    if ator.tipo_acesso != "FOCUS":
        # Administrador de cliente s� enxerga a pr�pria empresa.
        empresa_id = ator.empresa_id
    return usuario_service.listar_usuarios(
        db=db,
        skip=skip,
        limit=limit,
        busca=busca,
        ativo=ativo,
        setor_id=setor_id,
        empresa_id=empresa_id,
    )


@router.get("/me", response_model=UsuarioResponse)
def obter_meu_usuario(usuario: Usuario = Depends(get_current_user)):
    """Retorna os dados do usuário autenticado.

    Autenticação: obrigatória.
    Retorno: ``UsuarioResponse`` do próprio usuário.
    """
    return usuario


@router.patch("/me", response_model=UsuarioResponse)
def atualizar_meu_usuario(
    dados: UsuarioSelfUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Atualiza o próprio perfil do usuário autenticado.

    Usa o schema de autoatualização (``UsuarioSelfUpdate``), que restringe os
    campos que o usuário pode alterar. Apenas campos enviados são aplicados.

    Autenticação: obrigatória.
    Retorno: ``UsuarioResponse`` atualizado.
    """
    return usuario_service.atualizar_usuario(
        db, usuario, dados.model_dump(exclude_unset=True)
    )


@router.post("/me/treinamento-concluido", response_model=UsuarioResponse)
def concluir_treinamento(
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Marca o treinamento guiado do primeiro acesso como concluído.

    Autenticação: obrigatória.
    Retorno: ``UsuarioResponse`` atualizado.
    """
    usuario.onboarding_concluido = True
    db.commit()
    db.refresh(usuario)
    return usuario


@router.get("/{usuario_id}", response_model=UsuarioResponse)
def obter_usuario(
    usuario_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Consulta um usuário pelo identificador.

    Autenticação/permissão: somente o próprio usuário ou ADMIN.
    Retorno: ``UsuarioResponse`` ou HTTP 404 se não existir.
    """
    # Valida a permissão antes de buscar o registro.
    ensure_owner_or_admin(usuario, usuario_id)
    db_usuario = usuario_service.obter_usuario_por_id(db=db, usuario_id=usuario_id)
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    ensure_empresa_visivel(usuario, db_usuario.empresa_id)
    return db_usuario


@router.patch("/{usuario_id}", response_model=UsuarioResponse)
def atualizar_usuario(
    usuario_id: int,
    request: Request,
    dados: UsuarioUpdate,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente um usuário (visão administrativa).

    Apenas campos enviados são aplicados (``exclude_unset=True``).
    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``UsuarioResponse`` atualizado; HTTP 404 se não existir.
    """
    db_usuario = usuario_service.obter_usuario_por_id(db=db, usuario_id=usuario_id)
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    payload = dados.model_dump(exclude_unset=True)
    atualizado = usuario_service.atualizar_usuario(db, db_usuario, payload)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=ator.id,
        acao="atualizar",
        entidade="usuario",
        entidade_id=atualizado.id,
        detalhes={"campos": sorted(payload.keys())},
        ip=request.client.host if request.client else None,
    )
    return atualizado


@router.post("/{usuario_id}/desativar", response_model=UsuarioResponse)
def desativar_usuario(
    usuario_id: int,
    request: Request,
    db: Session = Depends(get_db),
    atual: Usuario = Depends(require_perfis("ADMIN")),
):
    """Desativa um usuário (mantém o registro, marca como inativo).

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``UsuarioResponse`` com o usuário desativado; HTTP 404 se não
    existir.
    """
    db_usuario = usuario_service.obter_usuario_por_id(db=db, usuario_id=usuario_id)
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    ensure_empresa_visivel(atual, db_usuario.empresa_id)
    resultado = usuario_service.desativar_usuario(db, db_usuario, usuario_atual_id=atual.id)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=atual.id,
        acao="desativar",
        entidade="usuario",
        entidade_id=resultado.id,
        detalhes={"email": resultado.email},
        ip=request.client.host if request.client else None,
    )
    return resultado


@router.post("/{usuario_id}/ativar", response_model=UsuarioResponse)
def ativar_usuario(
    usuario_id: int,
    request: Request,
    db: Session = Depends(get_db),
    ator: Usuario = Depends(require_perfis("ADMIN")),
):
    """Reativa um usuário previamente desativado.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``UsuarioResponse`` com o usuário reativado; HTTP 404 se não
    existir.
    """
    db_usuario = usuario_service.obter_usuario_por_id(db=db, usuario_id=usuario_id)
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    ensure_empresa_visivel(ator, db_usuario.empresa_id)
    resultado = usuario_service.reativar_usuario(db, db_usuario)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=ator.id,
        acao="ativar",
        entidade="usuario",
        entidade_id=resultado.id,
        detalhes={"email": resultado.email},
        ip=request.client.host if request.client else None,
    )
    return resultado


@router.delete("/{usuario_id}", response_model=Mensagem)
def deletar_usuario(
    usuario_id: int,
    request: Request,
    db: Session = Depends(get_db),
    atual: Usuario = Depends(require_perfis("ADMIN")),
):
    """Desativa um usuário (exclusão lógica).

    O administrador autenticado não pode desativar a própria conta
    (HTTP 400). Caso contrário, o registro é desativado em vez de removido.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``Mensagem`` de confirmação; HTTP 404 se o usuário não existir.
    """
    db_usuario = usuario_service.obter_usuario_por_id(db=db, usuario_id=usuario_id)
    if not db_usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    ensure_empresa_visivel(atual, db_usuario.empresa_id)
    usuario_service.desativar_usuario(db, db_usuario, usuario_atual_id=atual.id)
    auditoria_service.registrar_auditoria(
        db,
        usuario_id=atual.id,
        acao="desativar",
        entidade="usuario",
        entidade_id=usuario_id,
        detalhes={"email": db_usuario.email, "via": "delete"},
        ip=request.client.host if request.client else None,
    )
    return Mensagem(mensagem="Usuário desativado com sucesso")
