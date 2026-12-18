"""Modelos ORM da base comercial: planos e assinaturas por empresa.

Cada empresa possui uma assinatura (trial de 14 dias ou plano contratado).
O plano define o preço e os limites (usuários e armazenamento).
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Plano(Base):
    """Plano comercial com preço e limites (0 = ilimitado)."""

    __tablename__ = "planos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(80), nullable=False, unique=True, index=True)
    descricao = Column(String(255), nullable=True)
    preco_mensal = Column(Numeric(10, 2), default=0, nullable=False)
    # Limites do plano; 0 significa ilimitado.
    max_usuarios = Column(Integer, default=0, server_default="0", nullable=False)
    max_storage_mb = Column(Integer, default=0, server_default="0", nullable=False)
    # Plano interno da Focus: sem cobrança e sem expiração.
    interno = Column(Boolean, default=False, server_default="0", nullable=False)
    # Ordem de exibição na comparação de planos.
    ordem = Column(Integer, default=0, server_default="0", nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class Assinatura(Base):
    """Assinatura de uma empresa (trial, plano ativo ou pendente)."""

    __tablename__ = "assinaturas"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(
        Integer,
        ForeignKey("empresas.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    plano_id = Column(Integer, ForeignKey("planos.id"), nullable=False, index=True)
    # TRIAL, ATIVA, PENDENTE, VENCIDA, SUSPENSA ou CANCELADA.
    status = Column(
        String(20), default="TRIAL", server_default="TRIAL", nullable=False, index=True
    )
    # Fim do trial (14 dias por padrão).
    trial_fim = Column(DateTime(timezone=True), nullable=True)
    # Fim do período pago (renovação manual enquanto não há gateway).
    periodo_fim = Column(DateTime(timezone=True), nullable=True)
    data_inicio = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    atualizado_em = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    empresa = relationship("Empresa")
    plano = relationship("Plano")
