"""Serviço de solicitações de entrada em empresas.

Fluxo: usuário sem empresa informa o código (slug) de uma empresa, os
administradores dela recebem uma notificação e decidem. Aprovada a entrada,
o usuário é vinculado à empresa.
"""

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.model.empresa import Empresa
from app.model.solicitacao_entrada import SolicitacaoEntrada
from app.model.usuario import Usuario
from app.schemas.solicitacao_entrada_schema import (
    SolicitacaoCreate,
    SolicitacaoResponse,
)
from app.services import notificacao_service


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def serializar(solicitacao: SolicitacaoEntrada) -> SolicitacaoResponse:
    """Converte a solicitação (com nomes de empresa/usuário) na resposta da API."""
    return SolicitacaoResponse(
        id=solicitacao.id,
        empresa_id=solicitacao.empresa_id,
        empresa_nome=solicitacao.empresa.nome if solicitacao.empresa else None,
        usuario_id=solicitacao.usuario_id,
        usuario_nome=solicitacao.usuario.nome_completo if solicitacao.usuario else None,
        usuario_email=solicitacao.usuario.email if solicitacao.usuario else None,
        status=solicitacao.status,
        mensagem=solicitacao.mensagem,
        criado_em=solicitacao.criado_em,
        respondido_em=solicitacao.respondido_em,
    )


def _empresa_por_codigo(db: Session, codigo: str) -> Empresa:
    """Encontra a empresa pelo slug (código) informado."""
    empresa = (
        db.query(Empresa).filter(Empresa.slug == codigo.strip().lower()).first()
    )
    if empresa is None or not empresa.ativo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa não encontrada para este código",
        )
    return empresa


def solicitar_entrada(
    db: Session, usuario: Usuario, dados: SolicitacaoCreate
) -> SolicitacaoEntrada:
    """Registra o pedido de entrada e notifica os administradores da empresa."""
    if usuario.empresa_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sua conta já está vinculada a uma empresa",
        )

    empresa = _empresa_por_codigo(db, dados.codigo)

    pendente = (
        db.query(SolicitacaoEntrada)
        .filter(
            SolicitacaoEntrada.empresa_id == empresa.id,
            SolicitacaoEntrada.usuario_id == usuario.id,
            SolicitacaoEntrada.status == "PENDENTE",
        )
        .first()
    )
    if pendente is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Você já tem uma solicitação pendente para esta empresa",
        )

    solicitacao = SolicitacaoEntrada(
        empresa_id=empresa.id,
        usuario_id=usuario.id,
        mensagem=dados.mensagem,
    )
    db.add(solicitacao)
    db.commit()
    db.refresh(solicitacao)

    # Avisa todos os administradores ativos da empresa.
    administradores = (
        db.query(Usuario)
        .filter(
            Usuario.empresa_id == empresa.id,
            Usuario.perfil == "ADMIN",
            Usuario.ativo.is_(True),
        )
        .all()
    )
    if administradores:
        notificacao_service.criar_para_usuarios(
            db,
            [admin.id for admin in administradores],
            "Nova solicitação de entrada",
            f"{usuario.nome_completo} ({usuario.email}) pediu para entrar na empresa.",
            tipo="ALERTA",
            link="#/team",
        )
    return solicitacao


def listar_solicitacoes(
    db: Session,
    empresa_id: int,
    status_solicitacao: str | None = "PENDENTE",
    skip: int = 0,
    limit: int = 100,
):
    """Lista as solicitações de uma empresa (visão do administrador)."""
    from app.services.common_service import montar_pagina, paginar

    query = db.query(SolicitacaoEntrada).filter(
        SolicitacaoEntrada.empresa_id == empresa_id
    )
    if status_solicitacao:
        query = query.filter(SolicitacaoEntrada.status == status_solicitacao)
    query = query.order_by(SolicitacaoEntrada.criado_em.desc(), SolicitacaoEntrada.id.desc())
    items, total = paginar(query, skip, limit)
    pagina = montar_pagina(items, total, skip, limit)
    return {
        "items": [serializar(item) for item in pagina.items],
        "total": pagina.total,
        "skip": pagina.skip,
        "limit": pagina.limit,
    }


def decidir_solicitacao(
    db: Session,
    empresa_id: int,
    solicitacao_id: int,
    novo_status: str,
    ator: Usuario,
) -> SolicitacaoEntrada:
    """Aprova ou recusa uma solicitação, vinculando o usuário quando aprovada."""
    solicitacao = (
        db.query(SolicitacaoEntrada)
        .filter(
            SolicitacaoEntrada.id == solicitacao_id,
            SolicitacaoEntrada.empresa_id == empresa_id,
        )
        .first()
    )
    if solicitacao is None:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada")
    if solicitacao.status != "PENDENTE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta solicitação já foi respondida",
        )

    solicitacao.status = novo_status
    solicitacao.respondido_em = _agora()
    solicitacao.respondido_por_id = ator.id

    usuario = db.get(Usuario, solicitacao.usuario_id)
    if usuario is not None and novo_status == "APROVADA":
        # Só vincula se o usuário ainda não pertence a outra empresa.
        if usuario.empresa_id is None:
            usuario.empresa_id = empresa_id
            usuario.tipo_acesso = "CLIENTE"
            usuario.modulos_permitidos = None

    db.commit()
    db.refresh(solicitacao)

    if usuario is not None:
        aprovada = novo_status == "APROVADA"
        notificacao_service.criar_para_usuarios(
            db,
            [usuario.id],
            "Solicitação aprovada" if aprovada else "Solicitação recusada",
            (
                f"Seu pedido de entrada na empresa {solicitacao.empresa.nome} foi aprovado."
                if aprovada
                else f"Seu pedido de entrada na empresa {solicitacao.empresa.nome} foi recusado."
            ),
            tipo="SUCESSO" if aprovada else "ALERTA",
        )
    return solicitacao
