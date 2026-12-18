"""Schemas Pydantic de solicitações de entrada em empresas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

StatusSolicitacao = Literal["PENDENTE", "APROVADA", "RECUSADA"]


class SolicitacaoCreate(BaseModel):
    """Payload do usuário ainda sem empresa ao pedir entrada em uma empresa."""

    # Código da empresa (slug exibido no cadastro dela).
    codigo: str = Field(min_length=2, max_length=80)
    # Mensagem opcional para os administradores.
    mensagem: Optional[str] = Field(default=None, max_length=255)


class SolicitacaoDecisao(BaseModel):
    """Decisão do administrador sobre a solicitação."""

    status: Literal["APROVADA", "RECUSADA"]


class SolicitacaoResponse(BaseModel):
    """Dados da solicitação retornados pela API."""

    id: int
    empresa_id: int
    empresa_nome: Optional[str] = None
    usuario_id: int
    usuario_nome: Optional[str] = None
    usuario_email: Optional[str] = None
    status: str
    mensagem: Optional[str] = None
    criado_em: Optional[datetime] = None
    respondido_em: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
