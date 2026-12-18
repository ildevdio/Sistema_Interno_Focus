"""Serviço da base comercial: planos, assinaturas, trial e limites.

Regras principais:
- toda empresa nova ganha um trial de 14 dias no primeiro plano pago;
- a empresa interna da Focus usa o plano "Interno Focus" (sem cobrança e sem
  expiração);
- limites de usuários e armazenamento são verificados antes de criar usuários
  e gravar uploads (HTTP 402 quando excedidos ou com assinatura bloqueada).
"""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.tenant import definir_empresa, empresa_atual
from app.model.assinatura import Assinatura, Plano
from app.model.biblioteca import Arquivo
from app.model.usuario import Usuario
from app.schemas.assinatura_schema import (
    AssinaturaResponse,
    PlanoCreate,
    PlanoResponse,
    UsoResponse,
)

# Status que impedem novas operações de escrita (leitura continua liberada).
STATUS_BLOQUEADOS = {"VENCIDA", "SUSPENSA", "CANCELADA"}

# Catálogo inicial criado quando não há planos cadastrados.
PLANOS_PADRAO = [
    {
        "id": 1,
        "nome": "Interno Focus",
        "descricao": "Uso interno da Focus Solutions.",
        "preco_mensal": 0,
        "max_usuarios": 0,
        "max_storage_mb": 0,
        "interno": True,
        "ordem": 0,
    },
    {
        "id": 2,
        "nome": "Starter",
        "descricao": "Para equipes pequenas começarem organizadas.",
        "preco_mensal": 99,
        "max_usuarios": 5,
        "max_storage_mb": 5120,
        "interno": False,
        "ordem": 10,
    },
    {
        "id": 3,
        "nome": "Pro",
        "descricao": "Para times em crescimento que centralizam conhecimento.",
        "preco_mensal": 299,
        "max_usuarios": 20,
        "max_storage_mb": 51200,
        "interno": False,
        "ordem": 20,
    },
    {
        "id": 4,
        "nome": "Business",
        "descricao": "Para empresas com operação intensa e mais pessoas.",
        "preco_mensal": 699,
        "max_usuarios": 50,
        "max_storage_mb": 204800,
        "interno": False,
        "ordem": 30,
    },
    {
        "id": 5,
        "nome": "Enterprise",
        "descricao": "Limites sob medida, SSO e suporte dedicado (sob consulta).",
        "preco_mensal": 0,
        "max_usuarios": 0,
        "max_storage_mb": 0,
        "interno": False,
        "ordem": 40,
    },
]


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _utc(valor: datetime | None) -> datetime | None:
    """Normaliza datas para UTC (SQLite devolve datetimes sem timezone)."""
    if valor is None:
        return None
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


# ---------------------------------------------------------------- planos


def garantir_planos_padrao(db: Session) -> None:
    """Cria o catálogo inicial de planos quando a tabela está vazia."""
    if db.query(Plano).count() > 0:
        return
    for dados in PLANOS_PADRAO:
        db.add(Plano(**dados))
    db.commit()


def listar_planos(
    db: Session, ativo: bool | None = True, incluir_internos: bool = False
) -> list[Plano]:
    """Lista os planos ordenados para exibição.

    O plano interno da Focus fica de fora do catálogo por padrão: ele não é
    um produto comercializável. Focus ADMINs podem incluí-lo para gerenciar
    a assinatura da própria empresa.
    """
    query = db.query(Plano)
    if ativo is not None:
        query = query.filter(Plano.ativo == ativo)
    if not incluir_internos:
        query = query.filter(Plano.interno.is_(False))
    return query.order_by(Plano.ordem, Plano.id).all()


def obter_plano(db: Session, plano_id: int) -> Plano | None:
    return db.get(Plano, plano_id)


def criar_plano(db: Session, dados: PlanoCreate) -> Plano:
    """Cria um plano comercial (Focus admin)."""
    if db.query(Plano).filter(Plano.nome == dados.nome).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Já existe um plano com este nome"
        )
    plano = Plano(**dados.model_dump())
    db.add(plano)
    db.commit()
    db.refresh(plano)
    return plano


def atualizar_plano(db: Session, plano: Plano, dados: dict) -> Plano:
    """Atualiza parcialmente um plano."""
    if "nome" in dados and dados["nome"]:
        existente = (
            db.query(Plano)
            .filter(Plano.nome == dados["nome"], Plano.id != plano.id)
            .first()
        )
        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Já existe um plano com este nome",
            )
    for campo, valor in dados.items():
        setattr(plano, campo, valor)
    db.commit()
    db.refresh(plano)
    return plano


# ------------------------------------------------------------ assinaturas


def obter_assinatura(db: Session, empresa_id: int | None) -> Assinatura | None:
    """Retorna a assinatura da empresa, se existir."""
    if empresa_id is None:
        return None
    return db.query(Assinatura).filter(Assinatura.empresa_id == empresa_id).first()


def status_efetivo(assinatura: Assinatura) -> str:
    """Status considerando datas vencidas (trial/período pago)."""
    agora = _agora()
    if assinatura.status == "TRIAL" and _utc(assinatura.trial_fim) and _utc(assinatura.trial_fim) < agora:
        return "VENCIDA"
    if assinatura.status == "ATIVA" and _utc(assinatura.periodo_fim) and _utc(assinatura.periodo_fim) < agora:
        return "VENCIDA"
    return assinatura.status


def acesso_bloqueado(assinatura: Assinatura | None) -> bool:
    """Indica se a assinatura impede novas operações de escrita."""
    if assinatura is None:
        return False
    return status_efetivo(assinatura) in STATUS_BLOQUEADOS or assinatura.status in STATUS_BLOQUEADOS


def dias_restantes_trial(assinatura: Assinatura) -> int | None:
    """Dias restantes do trial (None quando não está em trial)."""
    if assinatura.status != "TRIAL" or not assinatura.trial_fim:
        return None
    restante = _utc(assinatura.trial_fim) - _agora()
    return max(0, restante.days)


def iniciar_trial(db: Session, empresa_id: int) -> Assinatura:
    """Cria o trial de 14 dias no primeiro plano pago disponível."""
    garantir_planos_padrao(db)
    plano = (
        db.query(Plano)
        .filter(Plano.interno.is_(False), Plano.ativo.is_(True))
        .order_by(Plano.ordem, Plano.id)
        .first()
    )
    if plano is None:  # catálogo vazio por alguma razão: usa qualquer plano
        plano = db.query(Plano).order_by(Plano.id).first()
    dias = get_settings().trial_dias
    assinatura = Assinatura(
        empresa_id=empresa_id,
        plano_id=plano.id,
        status="TRIAL",
        trial_fim=_agora() + timedelta(days=dias),
    )
    db.add(assinatura)
    db.commit()
    db.refresh(assinatura)
    return assinatura


def garantir_assinatura(db: Session, empresa_id: int) -> Assinatura:
    """Retorna a assinatura da empresa, criando uma quando ainda não existir.

    A empresa padráo (id 1) é a empresa interna da Focus: recebe o plano
    interno ativo, sem trial. As demais começam no trial de 14 dias.
    """
    assinatura = obter_assinatura(db, empresa_id)
    if assinatura is not None:
        return assinatura
    if empresa_id == 1:
        garantir_planos_padrao(db)
        plano = (
            db.query(Plano).filter(Plano.interno.is_(True)).order_by(Plano.id).first()
            or db.query(Plano).order_by(Plano.id).first()
        )
        assinatura = Assinatura(empresa_id=empresa_id, plano_id=plano.id, status="ATIVA")
        db.add(assinatura)
        db.commit()
        db.refresh(assinatura)
        return assinatura
    return iniciar_trial(db, empresa_id)


def solicitar_plano(db: Session, empresa_id: int, plano_id: int) -> Assinatura:
    """Registra o interesse em um plano (aguardando confirmação de pagamento)."""
    plano = obter_plano(db, plano_id)
    if not plano or not plano.ativo:
        raise HTTPException(status_code=404, detail="Plano não encontrado")

    assinatura = garantir_assinatura(db, empresa_id)

    assinatura.plano_id = plano_id
    assinatura.status = "PENDENTE"
    db.commit()
    db.refresh(assinatura)
    return assinatura


def atualizar_assinatura_admin(db: Session, empresa_id: int, dados: dict) -> Assinatura:
    """Ajusta plano/status/datas de uma empresa (Focus admin)."""
    assinatura = garantir_assinatura(db, empresa_id)
    if "plano_id" in dados and dados["plano_id"] is not None:
        if not obter_plano(db, dados["plano_id"]):
            raise HTTPException(status_code=404, detail="Plano não encontrado")
    for campo, valor in dados.items():
        setattr(assinatura, campo, valor)
    db.commit()
    db.refresh(assinatura)
    return assinatura


# ----------------------------------------------------------------- limites


def _contar_usuarios(db: Session, empresa_id: int) -> int:
    return (
        db.query(func.count(Usuario.id))
        .filter(Usuario.empresa_id == empresa_id)
        .scalar()
        or 0
    )


def _storage_bytes(db: Session, empresa_id: int) -> int:
    """Soma o armazenamento da empresa trocando o escopo da sessão se preciso."""
    atual = empresa_atual(db)
    definir_empresa(db, empresa_id)
    try:
        total = db.query(func.coalesce(func.sum(Arquivo.tamanho_bytes), 0)).scalar()
    finally:
        definir_empresa(db, atual)
    return int(total or 0)


def uso_da_empresa(db: Session, empresa_id: int) -> UsoResponse:
    """Uso atual de usuários e armazenamento da empresa."""
    return UsoResponse(
        usuarios=_contar_usuarios(db, empresa_id),
        storage_bytes=_storage_bytes(db, empresa_id),
    )


def verificar_assinatura_ativa(db: Session, empresa_id: int | None) -> Assinatura | None:
    """Garante que a assinatura permite operar; retorna None se não há controle."""
    assinatura = obter_assinatura(db, empresa_id)
    if assinatura is None:
        return None
    if acesso_bloqueado(assinatura):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                "Trial encerrado ou assinatura inativa. "
                "Regularize o plano na tela Assinatura para continuar."
            ),
        )
    return assinatura


def verificar_pode_criar_usuario(db: Session, empresa_id: int | None) -> None:
    """Aplica o limite de usuários do plano antes de criar um usuário."""
    assinatura = verificar_assinatura_ativa(db, empresa_id)
    if assinatura is None or empresa_id is None:
        return
    limite = assinatura.plano.max_usuarios or 0
    if limite and _contar_usuarios(db, empresa_id) >= limite:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                f"Limite de {limite} usuários do plano {assinatura.plano.nome} atingido. "
                "Faça upgrade do plano para adicionar mais pessoas."
            ),
        )


def verificar_pode_armazenar(db: Session, empresa_id: int | None, tamanho_novo: int) -> None:
    """Aplica o limite de armazenamento do plano antes de gravar um arquivo."""
    assinatura = verificar_assinatura_ativa(db, empresa_id)
    if assinatura is None or empresa_id is None:
        return
    limite_mb = assinatura.plano.max_storage_mb or 0
    if not limite_mb:
        return
    usado = _storage_bytes(db, empresa_id)
    if usado + tamanho_novo > limite_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                f"Armazenamento do plano {assinatura.plano.nome} esgotado "
                f"({limite_mb} MB). Faça upgrade ou remova arquivos."
            ),
        )


# ------------------------------------------------------------- serialização


def serializar_assinatura(db: Session, assinatura: Assinatura) -> AssinaturaResponse:
    """Monta a resposta completa (plano, status efetivo, trial e uso)."""
    empresa = assinatura.empresa
    return AssinaturaResponse(
        id=assinatura.id,
        empresa_id=assinatura.empresa_id,
        empresa_nome=empresa.nome if empresa else None,
        plano=PlanoResponse.model_validate(assinatura.plano),
        status=assinatura.status,
        status_efetivo=status_efetivo(assinatura),
        trial_fim=assinatura.trial_fim,
        periodo_fim=assinatura.periodo_fim,
        dias_restantes_trial=dias_restantes_trial(assinatura),
        uso=uso_da_empresa(db, assinatura.empresa_id),
    )
