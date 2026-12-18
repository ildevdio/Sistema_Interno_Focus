"""Serviço de reuniões.

Gerencia listagem/filtros e CRUD de reuniões, validação de participantes,
detecção de conflitos de horário (considerando criador e participantes) e
inclusão/remoção de participantes em reuniões existentes.
"""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.tenant import empresa_atual
from app.model.agenda import Reuniao
from app.model.usuario import Usuario
from app.schemas.reuniao_schema import ReuniaoCreate
from app.services.common_service import montar_pagina, paginar


def obter_reuniao_por_id(db: Session, reuniao_id: int) -> Reuniao | None:
    """Busca uma reunião pelo ID.

    Args:
        db: Sessão do SQLAlchemy.
        reuniao_id: Identificador primário da reunião.

    Returns:
        A reunião encontrada ou ``None``.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    return db.get(Reuniao, reuniao_id)


def listar_reunioes(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    busca: str | None = None,
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
    criador_id: int | None = None,
    participante_id: int | None = None,
):
    """Lista reuniões com filtros de texto, período, criador e participante.

    Args:
        db: Sessão do SQLAlchemy.
        skip: Offset da paginação.
        limit: Máximo de reuniões retornadas.
        busca: Texto parcial pesquisado em título e descrição.
        data_inicio: Limite inferior (inclusivo) do início da reunião.
        data_fim: Limite superior (inclusivo) do início da reunião.
        criador_id: ID do criador da reunião.
        participante_id: ID de um participante que deve estar na reunião.

    Returns:
        Um objeto ``Page`` com as reuniões e o total filtrado.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    query = db.query(Reuniao)
    if busca:
        termo = f"%{busca}%"
        # Pesquisa no título OU na descrição.
        query = query.filter(Reuniao.titulo.ilike(termo) | Reuniao.descricao.ilike(termo))
    if data_inicio:
        query = query.filter(Reuniao.data_hora_inicio >= _normalizar_datetime(data_inicio))
    if data_fim:
        query = query.filter(Reuniao.data_hora_inicio <= _normalizar_datetime(data_fim))
    if criador_id is not None:
        query = query.filter(Reuniao.criador_id == criador_id)
    if participante_id is not None:
        # ``any`` gera EXISTS sobre a relação many-to-many de participantes.
        query = query.filter(Reuniao.participantes.any(Usuario.id == participante_id))

    # Ordena cronologicamente pelo início.
    query = query.order_by(Reuniao.data_hora_inicio)
    items, total = paginar(query, skip, limit)
    return montar_pagina(items, total, skip, limit)


def listar_proximas(db: Session, limite: int = 5) -> list[Reuniao]:
    """Retorna as próximas reuniões a partir do momento atual.

    Args:
        db: Sessão do SQLAlchemy.
        limite: Quantidade máxima de reuniões a retornar.

    Returns:
        Lista de reuniões futuras ordenadas cronologicamente.

    Raises:
        Erros de banco são propagados.
    """
    agora = datetime.now(timezone.utc)
    return (
        db.query(Reuniao)
        # Apenas reuniões cujo início ainda não passou.
        .filter(Reuniao.data_hora_inicio >= agora)
        .order_by(Reuniao.data_hora_inicio)
        .limit(limite)
        .all()
    )


def _normalizar_datetime(valor: datetime) -> datetime:
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def _validar_periodo(inicio: datetime, fim: datetime) -> tuple[datetime, datetime]:
    inicio = _normalizar_datetime(inicio)
    fim = _normalizar_datetime(fim)
    if fim <= inicio:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A data/hora de fim deve ser posterior à de início",
        )
    return inicio, fim


def _buscar_participantes(db: Session, ids: list[int]) -> list[Usuario]:
    """Carrega os usuários participantes a partir de uma lista de IDs.

    Args:
        db: Sessão do SQLAlchemy.
        ids: IDs dos participantes desejados.

    Returns:
        Lista de usuários encontrados (vazia se ``ids`` estiver vazia).

    Raises:
        HTTPException: 404 quando algum ID informado não existe, listando os
            IDs faltantes de forma ordenada.
    """
    # Lista vazia: não há nada a validar nem buscar.
    if not ids:
        return []
    consulta = db.query(Usuario).filter(Usuario.id.in_(ids))
    # Isolamento multiempresa: só aceita participantes da empresa atual.
    empresa_id = empresa_atual(db)
    if empresa_id is not None:
        consulta = consulta.filter(Usuario.empresa_id == empresa_id)
    participantes = consulta.all()
    # Conjunto dos IDs efetivamente encontrados.
    encontrados = {p.id for p in participantes}
    # Diferença entre os IDs pedidos e os encontrados.
    faltantes = set(ids) - encontrados
    if faltantes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Participantes não encontrados: {sorted(faltantes)}",
        )
    return participantes


def _verificar_conflito(
    db: Session,
    inicio: datetime,
    fim: datetime,
    usuario_ids: list[int],
    ignorar_reuniao_id: int | None = None,
) -> None:
    if not usuario_ids:
        return
    inicio, fim = _validar_periodo(inicio, fim)
    query = db.query(Reuniao).filter(
        Reuniao.data_hora_inicio < fim,
        Reuniao.data_hora_fim > inicio,
        or_(
            Reuniao.criador_id.in_(usuario_ids),
            Reuniao.participantes.any(Usuario.id.in_(usuario_ids)),
        ),
    )
    if ignorar_reuniao_id is not None:
        query = query.filter(Reuniao.id != ignorar_reuniao_id)
    if query.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Existe conflito de horário com outra reunião para um dos participantes",
        )


def criar_reuniao(db: Session, reuniao: ReuniaoCreate, criador_id: int) -> Reuniao:
    inicio, fim = _validar_periodo(reuniao.data_hora_inicio, reuniao.data_hora_fim)
    participantes = _buscar_participantes(db, reuniao.participantes_ids)
    ids_envolvidos = list({criador_id, *reuniao.participantes_ids})
    _verificar_conflito(db, inicio, fim, ids_envolvidos)

    db_reuniao = Reuniao(
        titulo=reuniao.titulo,
        descricao=reuniao.descricao,
        data_hora_inicio=inicio,
        data_hora_fim=fim,
        link_reuniao=reuniao.link_reuniao,
        criador_id=criador_id,
        participantes=participantes,
    )
    db.add(db_reuniao)
    db.commit()
    db.refresh(db_reuniao)
    return db_reuniao


def atualizar_reuniao(db: Session, db_reuniao: Reuniao, dados: dict) -> Reuniao:
    participantes_ids = dados.pop("participantes_ids", None)
    inicio = dados.get("data_hora_inicio", db_reuniao.data_hora_inicio)
    fim = dados.get("data_hora_fim", db_reuniao.data_hora_fim)
    inicio, fim = _validar_periodo(inicio, fim)

    if participantes_ids is not None:
        participantes = _buscar_participantes(db, participantes_ids)
        db_reuniao.participantes = participantes
        ids_envolvidos = list({db_reuniao.criador_id, *participantes_ids})
        _verificar_conflito(db, inicio, fim, ids_envolvidos, ignorar_reuniao_id=db_reuniao.id)
    elif "data_hora_inicio" in dados or "data_hora_fim" in dados:
        ids_envolvidos = [db_reuniao.criador_id, *[p.id for p in db_reuniao.participantes]]
        _verificar_conflito(db, inicio, fim, ids_envolvidos, ignorar_reuniao_id=db_reuniao.id)

    dados["data_hora_inicio"] = inicio
    dados["data_hora_fim"] = fim
    for campo, valor in dados.items():
        setattr(db_reuniao, campo, valor)

    db.commit()
    db.refresh(db_reuniao)
    return db_reuniao


def adicionar_participante(db: Session, db_reuniao: Reuniao, usuario: Usuario) -> Reuniao:
    """Adiciona um participante à reunião, evitando duplicidade.

    Args:
        db: Sessão do SQLAlchemy.
        db_reuniao: Reunião que receberá o participante.
        usuario: Usuário a ser adicionado.

    Returns:
        A reunião (atualizada quando houve inclusão).

    Raises:
        Erros de banco são propagados.
    """
    # Só persiste quando o usuário ainda não participa da reunião.
    if usuario not in db_reuniao.participantes:
        db_reuniao.participantes.append(usuario)
        db.commit()
        db.refresh(db_reuniao)
    return db_reuniao


def remover_participante(db: Session, db_reuniao: Reuniao, usuario: Usuario) -> Reuniao:
    """Remove um participante da reunião, se presente.

    Args:
        db: Sessão do SQLAlchemy.
        db_reuniao: Reunião da qual o participante será removido.
        usuario: Usuário a ser removido.

    Returns:
        A reunião (atualizada quando houve remoção).

    Raises:
        Erros de banco são propagados.
    """
    # Só persiste quando o usuário realmente está na relação.
    if usuario in db_reuniao.participantes:
        db_reuniao.participantes.remove(usuario)
        db.commit()
        db.refresh(db_reuniao)
    return db_reuniao


def deletar_reuniao(db: Session, db_reuniao: Reuniao) -> None:
    """Remove uma reunião do banco.

    Args:
        db: Sessão do SQLAlchemy.
        db_reuniao: Reunião a ser removida.

    Returns:
        ``None``.

    Raises:
        Erros de banco são propagados.
    """
    db.delete(db_reuniao)
    db.commit()
