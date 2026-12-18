"""Modelo ORM de tokens de uso único.

Armazena os tokens de convite e de recuperação de senha. O valor bruto nunca é
persistido: apenas o hash SHA-256, a validade e o momento de uso.
"""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class TokenAcesso(Base):
    """Token de uso único vinculado a um usuário (convite ou reset de senha)."""

    __tablename__ = "tokens_acesso"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Finalidade do token: CONVITE ou RESET_SENHA.
    tipo = Column(String(20), nullable=False, index=True)
    # Hash SHA-256 do token (o valor bruto vai apenas no link).
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    expira_em = Column(DateTime(timezone=True), nullable=False)
    # Preenchido quando o token é consumido (uso único).
    usado_em = Column(DateTime(timezone=True), nullable=True)
    criado_em = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    usuario = relationship("Usuario")
