"""Serviço da configuração de Sessões do backlog.

Gerencia tipos de item, etapas do kanban, campos extras e sessões nomeadas,
além de validar os valores usados pelos itens contra essa configuração
(com fallback para os valores históricos quando nada foi configurado).
"""

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.model.backlog import (
    BacklogCampo,
    BacklogEtapa,
    BacklogSessao,
    BacklogTipo,
    ItemBacklog,
)
from app.schemas.backlog_config_schema import (
    BacklogCampoCreate,
    BacklogSessaoCreate,
    BacklogTipoCreate,
)
from app.schemas.backlog_schema import ETAPAS_BACKLOG_PADRAO, TIPOS_BACKLOG_PADRAO

# Modelos gerenciados pela configuração (usados em helpers genéricos).
MODELOS_CONFIG = {
    "tipo": BacklogTipo,
    "etapa": BacklogEtapa,
    "campo": BacklogCampo,
    "sessao": BacklogSessao,
}


def _proxima_ordem(db: Session, modelo) -> int:
    """Calcula a próxima posição de ordenação para o modelo informado."""
    atual = db.query(func.max(modelo.ordem)).scalar()
    return int(atual or 0) + 1


def _obter_ou_404(db: Session, modelo, registro_id: int, rotulo: str):
    """Busca um registro da configuração ou responde 404."""
    registro = db.get(modelo, registro_id)
    if not registro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{rotulo} não encontrado(a)",
        )
    return registro


def _aplicar(db: Session, registro, dados: dict):
    """Aplica campos recebidos, persiste e recarrega o registro."""
    for campo, valor in dados.items():
        setattr(registro, campo, valor)
    db.commit()
    db.refresh(registro)
    return registro


# ---- Tipos de item ----


def listar_tipos(db: Session, ativo: bool | None = None) -> list[BacklogTipo]:
    """Lista os tipos de item da empresa atual."""
    query = db.query(BacklogTipo)
    if ativo is not None:
        query = query.filter(BacklogTipo.ativo.is_(ativo))
    return query.order_by(BacklogTipo.ordem, BacklogTipo.nome).all()


def criar_tipo(db: Session, dados: BacklogTipoCreate) -> BacklogTipo:
    """Cria um tipo de item."""
    tipo = BacklogTipo(
        nome=dados.nome.strip().upper(),
        cor=dados.cor,
        ordem=dados.ordem or _proxima_ordem(db, BacklogTipo),
        ativo=dados.ativo,
    )
    db.add(tipo)
    db.commit()
    db.refresh(tipo)
    return tipo


def atualizar_tipo(db: Session, tipo_id: int, dados: dict) -> BacklogTipo:
    """Atualiza parcialmente um tipo de item."""
    tipo = _obter_ou_404(db, BacklogTipo, tipo_id, "Tipo")
    if isinstance(dados.get("nome"), str):
        dados["nome"] = dados["nome"].strip().upper()
    return _aplicar(db, tipo, dados)


def deletar_tipo(db: Session, tipo_id: int) -> None:
    """Remove um tipo de item (itens existentes mantêm o texto do tipo)."""
    tipo = _obter_ou_404(db, BacklogTipo, tipo_id, "Tipo")
    db.delete(tipo)
    db.commit()


# ---- Etapas do kanban ----


def listar_etapas(db: Session, ativo: bool | None = None) -> list[BacklogEtapa]:
    """Lista as etapas (colunas) do kanban da empresa atual."""
    query = db.query(BacklogEtapa)
    if ativo is not None:
        query = query.filter(BacklogEtapa.ativo.is_(ativo))
    return query.order_by(BacklogEtapa.ordem, BacklogEtapa.nome).all()


def criar_etapa(db: Session, dados) -> BacklogEtapa:
    """Cria uma etapa do kanban."""
    etapa = BacklogEtapa(
        nome=dados.nome.strip().upper(),
        cor=dados.cor,
        ordem=dados.ordem or _proxima_ordem(db, BacklogEtapa),
        ativo=dados.ativo,
    )
    db.add(etapa)
    db.commit()
    db.refresh(etapa)
    return etapa


def atualizar_etapa(db: Session, etapa_id: int, dados: dict) -> BacklogEtapa:
    """Atualiza parcialmente uma etapa."""
    etapa = _obter_ou_404(db, BacklogEtapa, etapa_id, "Etapa")
    if isinstance(dados.get("nome"), str):
        dados["nome"] = dados["nome"].strip().upper()
    return _aplicar(db, etapa, dados)


def deletar_etapa(db: Session, etapa_id: int) -> None:
    """Remove uma etapa (itens existentes mantêm o texto da etapa)."""
    etapa = _obter_ou_404(db, BacklogEtapa, etapa_id, "Etapa")
    db.delete(etapa)
    db.commit()


# ---- Campos extras ----


def listar_campos(db: Session, ativo: bool | None = None) -> list[BacklogCampo]:
    """Lista os campos extras do formulário de item."""
    query = db.query(BacklogCampo)
    if ativo is not None:
        query = query.filter(BacklogCampo.ativo.is_(ativo))
    return query.order_by(BacklogCampo.ordem, BacklogCampo.nome).all()


def criar_campo(db: Session, dados: BacklogCampoCreate) -> BacklogCampo:
    """Cria um campo extra."""
    campo = BacklogCampo(
        nome=dados.nome.strip(),
        tipo_campo=dados.tipo_campo,
        opcoes=dados.opcoes,
        obrigatorio=dados.obrigatorio,
        ordem=dados.ordem or _proxima_ordem(db, BacklogCampo),
        ativo=dados.ativo,
    )
    db.add(campo)
    db.commit()
    db.refresh(campo)
    return campo


def atualizar_campo(db: Session, campo_id: int, dados: dict) -> BacklogCampo:
    """Atualiza parcialmente um campo extra."""
    campo = _obter_ou_404(db, BacklogCampo, campo_id, "Campo")
    return _aplicar(db, campo, dados)


def deletar_campo(db: Session, campo_id: int) -> None:
    """Remove um campo extra."""
    campo = _obter_ou_404(db, BacklogCampo, campo_id, "Campo")
    db.delete(campo)
    db.commit()


# ---- Sessões kanban ----


def listar_sessoes(db: Session, ativa: bool | None = None) -> list[BacklogSessao]:
    """Lista as sessões kanban da empresa atual."""
    query = db.query(BacklogSessao)
    if ativa is not None:
        query = query.filter(BacklogSessao.ativa.is_(ativa))
    return query.order_by(BacklogSessao.ordem, BacklogSessao.nome).all()


def obter_sessao(db: Session, sessao_id: int) -> BacklogSessao | None:
    """Busca uma sessão pelo id (respeitando o isolamento de empresa)."""
    return db.get(BacklogSessao, sessao_id)


def criar_sessao(
    db: Session, dados: BacklogSessaoCreate, criador_id: int
) -> BacklogSessao:
    """Cria uma sessão kanban nomeada."""
    sessao = BacklogSessao(
        nome=dados.nome.strip(),
        descricao=dados.descricao,
        ordem=dados.ordem or _proxima_ordem(db, BacklogSessao),
        ativa=dados.ativa,
        criador_id=criador_id,
    )
    db.add(sessao)
    db.commit()
    db.refresh(sessao)
    return sessao


def atualizar_sessao(db: Session, sessao_id: int, dados: dict) -> BacklogSessao:
    """Atualiza parcialmente uma sessão."""
    sessao = _obter_ou_404(db, BacklogSessao, sessao_id, "Sessão")
    return _aplicar(db, sessao, dados)


def deletar_sessao(db: Session, sessao_id: int) -> None:
    """Remove uma sessão; os itens voltam para a aba "Geral" (FK SET NULL)."""
    sessao = _obter_ou_404(db, BacklogSessao, sessao_id, "Sessão")
    db.query(ItemBacklog).filter(ItemBacklog.sessao_id == sessao.id).update(
        {"sessao_id": None}, synchronize_session=False
    )
    db.delete(sessao)
    db.commit()


# ---- Validações usadas pelos itens ----


def _validar_valor_configuravel(
    valor: str,
    configurados: list[str],
    padroes: tuple[str, ...],
    rotulo: str,
) -> None:
    """Aceita o valor se estiver na configuração ou, sem config, nos padrões."""
    normalizado = (valor or "").strip().upper()
    permitidos = configurados or list(padroes)
    if normalizado not in {item.upper() for item in permitidos}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{rotulo} inválido(a): {valor}",
        )


def validar_tipo_item(db: Session, tipo: str) -> None:
    """Valida o tipo do item contra os tipos ativos (ou os padrões históricos)."""
    nomes = [item.nome for item in listar_tipos(db, ativo=True)]
    _validar_valor_configuravel(tipo, nomes, TIPOS_BACKLOG_PADRAO, "Tipo")


def validar_etapa_item(db: Session, etapa: str) -> None:
    """Valida a etapa do item contra as etapas ativas (ou os padrões históricos)."""
    nomes = [item.nome for item in listar_etapas(db, ativo=True)]
    _validar_valor_configuravel(etapa, nomes, ETAPAS_BACKLOG_PADRAO, "Etapa")


def validar_sessao(db: Session, sessao_id: int | None) -> None:
    """Garante que a sessão informada existe na empresa atual (ou é nula)."""
    if sessao_id is None:
        return
    if not obter_sessao(db, sessao_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Sessão não encontrada"
        )
