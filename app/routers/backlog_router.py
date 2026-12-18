"""Router do backlog de itens (ideias, tarefas e melhorias).

Permite criar, listar com filtros, consultar, atualizar, alterar status e
excluir itens de backlog. Cada item é associado ao usuário que o criou
(``autor_id``), obtido do token.

Endpoints expostos (prefixo ``/api/backlog``):
- ``POST /``                -> cria item;
- ``GET /``                 -> listagem paginada com filtros;
- ``GET /{item_id}``        -> consulta item;
- ``PATCH /{item_id}``      -> atualização parcial;
- ``PATCH /{item_id}/status`` -> altera somente o status;
- ``DELETE /{item_id}``     -> exclusão.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import ensure_owner_or_admin, get_current_user, require_modulo
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.backlog_schema import (
    BacklogCreate,
    BacklogResponse,
    BacklogStatusUpdate,
    BacklogUpdate,
)
from app.schemas.common import Mensagem, Page
from app.services import backlog_service

# Prefixo e tag OpenAPI aplicados às rotas do backlog.
router = APIRouter(prefix="/api/backlog", tags=["Backlog"])


@router.post("/", response_model=BacklogResponse, status_code=status.HTTP_201_CREATED)
def criar_item_backlog(
    item: BacklogCreate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_modulo("backlogs")),
):
    """Cria um novo item de backlog para o usuário autenticado.

    O autor é sempre o usuário do token (``autor_id=usuario.id``).
    Autenticação: obrigatória.
    Retorno: ``BacklogResponse`` do item criado (HTTP 201).
    """
    return backlog_service.criar_item(db=db, item=item, autor_id=usuario.id)


@router.get("/", response_model=Page[BacklogResponse])
def listar_itens_backlog(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    busca: str | None = None,
    status_item: str | None = Query(None, alias="status"),
    tipo: str | None = None,
    prioridade: str | None = None,
    setor_id: int | None = None,
    autor_id: int | None = None,
    sessao_id: int | None = None,
    sem_sessao: bool = False,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Lista itens de backlog com paginação e filtros opcionais.

    ``skip``/``limit`` controlam a paginação (máximo de 500 por página).
    O filtro de status é exposto como query ``status`` via ``alias``.
    ``sessao_id`` restringe à sessão kanban informada e ``sem_sessao`` aos
    itens da aba "Geral".

    Autenticação: obrigatória.
    Retorno: ``Page[BacklogResponse]`` com total e itens da página.
    """
    return backlog_service.listar_itens(
        db=db,
        skip=skip,
        limit=limit,
        busca=busca,
        status_item=status_item,
        tipo=tipo,
        prioridade=prioridade,
        setor_id=setor_id,
        autor_id=autor_id,
        sessao_id=sessao_id,
        sem_sessao=sem_sessao,
    )


@router.get("/{item_id}", response_model=BacklogResponse)
def obter_item_backlog(
    item_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_modulo("backlogs")),
):
    """Consulta um item de backlog pelo identificador.

    Autenticação: obrigatória.
    Retorno: ``BacklogResponse`` ou HTTP 404 se não existir.
    """
    db_item = backlog_service.obter_item_por_id(db=db, item_id=item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item do backlog não encontrado")
    return db_item


@router.patch("/{item_id}", response_model=BacklogResponse)
def atualizar_item_backlog(
    item_id: int,
    dados: BacklogUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_modulo("backlogs")),
):
    """Atualiza parcialmente um item de backlog.

    Apenas campos enviados são aplicados (``exclude_unset=True``).

    Autenticação/permissão: somente o autor ou ADMIN.
    Retorno: ``BacklogResponse`` atualizado; HTTP 404 se não existir.
    """
    db_item = backlog_service.obter_item_por_id(db=db, item_id=item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item do backlog não encontrado")
    # Garante que o usuário seja o autor do item ou administrador.
    ensure_owner_or_admin(usuario, db_item.autor_id)
    return backlog_service.atualizar_item(db, db_item, dados.model_dump(exclude_unset=True))


@router.patch("/{item_id}/status", response_model=BacklogResponse)
def alterar_status_backlog(
    item_id: int,
    dados: BacklogStatusUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_modulo("backlogs")),
):
    """Altera somente o status de um item de backlog.

    Autenticação/permissão: somente o autor ou ADMIN.
    Retorno: ``BacklogResponse`` com o novo status.
    """
    db_item = backlog_service.obter_item_por_id(db=db, item_id=item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item do backlog não encontrado")
    ensure_owner_or_admin(usuario, db_item.autor_id)
    return backlog_service.mudar_status(db, db_item, dados.status)


@router.delete("/{item_id}", response_model=Mensagem)
def deletar_item_backlog(
    item_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_modulo("backlogs")),
):
    """Exclui um item de backlog.

    Autenticação/permissão: somente o autor ou ADMIN.
    Retorno: ``Mensagem`` de confirmação; HTTP 404 se não existir.
    """
    db_item = backlog_service.obter_item_por_id(db=db, item_id=item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item do backlog não encontrado")
    ensure_owner_or_admin(usuario, db_item.autor_id)
    backlog_service.deletar_item(db, db_item)
    return Mensagem(mensagem="Item do backlog excluído com sucesso")
