"""Schemas de auditoria."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AuditoriaResponse(BaseModel):
    id: int
    usuario_id: Optional[int] = None
    usuario_nome: Optional[str] = None
    chatbot_id: Optional[int] = None
    acao: str
    entidade: str
    entidade_id: Optional[int] = None
    detalhes: Optional[str] = None
    ip: Optional[str] = None
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
