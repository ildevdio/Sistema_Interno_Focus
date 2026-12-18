"""Serviço de auditoria (trilha básica)."""

import json
from typing import Any

from sqlalchemy.orm import Session, joinedload

from app.model.auditoria import Auditoria
from app.schemas.auditoria_schema import AuditoriaResponse
from app.services.common_service import montar_pagina, paginar


def registrar_auditoria(
    db: Session,
    *,
    usuario_id: int | None,
    acao: str,
    entidade: str,
    entidade_id: int | None = None,
    chatbot_id: int | None = None,
    detalhes: dict[str, Any] | None = None,
    ip: str | None = None,
) -> Auditoria:
    """Grava um evento na trilha de auditoria.

    O ``chatbot_id`` permite filtrar a atividade de um assistente de IA
    específico sem depender de consultas ao JSON de detalhes.
    """
    registro = Auditoria(
        usuario_id=usuario_id,
        chatbot_id=chatbot_id,
        acao=acao,
        entidade=entidade,
        entidade_id=entidade_id,
        detalhes=json.dumps(detalhes, ensure_ascii=False) if detalhes is not None else None,
        ip=ip,
    )
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro


def registrar_evento(
    db: Session,
    *,
    usuario_id: int | None,
    ip: str | None,
    acao: str,
    entidade: str,
    entidade_id: int | None = None,
    chatbot_id: int | None = None,
    detalhes: dict[str, Any] | None = None,
) -> Auditoria | None:
    """Registra um evento sem propagar falhas de auditoria para a operação.

    Diferente de ``registrar_auditoria``, qualquer erro aqui é engolido (com
    rollback): a ação de negócio já foi concluída e não deve ser desfeita por
    causa da trilha.

    Returns:
        O registro criado ou ``None`` quando a gravação falhou.
    """
    try:
        return registrar_auditoria(
            db,
            usuario_id=usuario_id,
            acao=acao,
            entidade=entidade,
            entidade_id=entidade_id,
            chatbot_id=chatbot_id,
            detalhes=detalhes,
            ip=ip,
        )
    except Exception:
        db.rollback()
        return None


def listar_auditorias(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 100,
    usuario_id: int | None = None,
    chatbot_id: int | None = None,
    entidade: str | None = None,
    acao: str | None = None,
):
    """Lista a trilha de auditoria em ordem decrescente, com filtros opcionais."""
    query = (
        db.query(Auditoria)
        .options(joinedload(Auditoria.usuario))
        .order_by(Auditoria.criado_em.desc(), Auditoria.id.desc())
    )
    if usuario_id is not None:
        query = query.filter(Auditoria.usuario_id == usuario_id)
    if chatbot_id is not None:
        query = query.filter(Auditoria.chatbot_id == chatbot_id)
    if entidade:
        query = query.filter(Auditoria.entidade == entidade)
    if acao:
        query = query.filter(Auditoria.acao == acao)
    items, total = paginar(query, skip, limit)
    return montar_pagina(items, total, skip, limit)


def serializar_auditoria(registro: Auditoria) -> AuditoriaResponse:
    """Converte um registro ORM no schema de resposta (incluindo o nome do autor)."""
    return AuditoriaResponse(
        id=registro.id,
        usuario_id=registro.usuario_id,
        usuario_nome=registro.usuario.nome_completo if registro.usuario else None,
        chatbot_id=registro.chatbot_id,
        acao=registro.acao,
        entidade=registro.entidade,
        entidade_id=registro.entidade_id,
        detalhes=registro.detalhes,
        ip=registro.ip,
        criado_em=registro.criado_em,
    )
