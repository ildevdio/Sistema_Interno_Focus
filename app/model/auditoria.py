"""Modelo ORM de trilha de auditoria."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Auditoria(Base):
    """Registro simples de auditoria de ações relevantes."""

    __tablename__ = "auditorias"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True)
    # Chatbot relacionado ao evento (quando a ação é do módulo de IA).
    chatbot_id = Column(Integer, ForeignKey("chatbots.id", ondelete="SET NULL"), nullable=True, index=True)
    acao = Column(String(80), nullable=False, index=True)
    entidade = Column(String(80), nullable=False, index=True)
    entidade_id = Column(Integer, nullable=True)
    detalhes = Column(Text, nullable=True)
    ip = Column(String(64), nullable=True)
    criado_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    usuario = relationship("Usuario")
