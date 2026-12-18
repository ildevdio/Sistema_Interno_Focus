"""Modelo ORM de solicitações de entrada em uma empresa.

Usuário recém-cadastrado e sem empresa pode informar o código de uma empresa
existente; a solicitação chega aos administradores dela, que aprovam ou
recusam. Aprovada, o usuário é vinculado à empresa.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class SolicitacaoEntrada(Base):
    """Pedido de vínculo de um usuário a uma empresa."""

    __tablename__ = "solicitacoes_entrada"

    id = Column(Integer, primary_key=True, index=True)
    # Empresa consultada. Sem filtro automático de tenant: o pedido é criado
    # por usuário ainda sem empresa, e o serviço restringe por empresa nas
    # consultas administrativas.
    empresa_id = Column(
        Integer, ForeignKey("empresas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # PENDENTE, APROVADA ou RECUSADA.
    status = Column(
        String(20), default="PENDENTE", server_default="PENDENTE", nullable=False, index=True
    )
    # Mensagem opcional do solicitante.
    mensagem = Column(String(255), nullable=True)
    criado_em = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    respondido_em = Column(DateTime(timezone=True), nullable=True)
    respondido_por_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )

    empresa = relationship("Empresa")
    usuario = relationship("Usuario", foreign_keys=[usuario_id])
    respondido_por = relationship("Usuario", foreign_keys=[respondido_por_id])
