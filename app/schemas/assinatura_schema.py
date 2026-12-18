"""Schemas Pydantic da base comercial (planos e assinaturas)."""

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

StatusAssinatura = Literal[
    "TRIAL", "ATIVA", "PENDENTE", "VENCIDA", "SUSPENSA", "CANCELADA"
]


class PlanoCreate(BaseModel):
    """Payload de criação de um plano comercial."""

    nome: str = Field(min_length=2, max_length=80)
    descricao: Optional[str] = Field(default=None, max_length=255)
    preco_mensal: Decimal = Field(default=Decimal("0"), ge=0)
    # 0 = ilimitado.
    max_usuarios: int = Field(default=0, ge=0)
    max_storage_mb: int = Field(default=0, ge=0)
    interno: bool = False
    ordem: int = Field(default=0, ge=0)
    ativo: bool = True


class PlanoUpdate(BaseModel):
    """Payload de atualização parcial de um plano."""

    nome: Optional[str] = Field(default=None, min_length=2, max_length=80)
    descricao: Optional[str] = Field(default=None, max_length=255)
    preco_mensal: Optional[Decimal] = Field(default=None, ge=0)
    max_usuarios: Optional[int] = Field(default=None, ge=0)
    max_storage_mb: Optional[int] = Field(default=None, ge=0)
    interno: Optional[bool] = None
    ordem: Optional[int] = Field(default=None, ge=0)
    ativo: Optional[bool] = None


class PlanoResponse(BaseModel):
    """Dados de um plano retornados pela API."""

    id: int
    nome: str
    descricao: Optional[str] = None
    preco_mensal: Decimal
    max_usuarios: int
    max_storage_mb: int
    interno: bool
    ordem: int
    ativo: bool

    model_config = ConfigDict(from_attributes=True)


class UsoResponse(BaseModel):
    """Uso atual da empresa em relação ao plano."""

    usuarios: int
    storage_bytes: int


class AssinaturaResponse(BaseModel):
    """Assinatura de uma empresa com plano, status efetivo e uso."""

    id: int
    empresa_id: int
    empresa_nome: Optional[str] = None
    plano: PlanoResponse
    status: str
    # Status considerando trial/período vencidos.
    status_efetivo: str
    trial_fim: Optional[datetime] = None
    periodo_fim: Optional[datetime] = None
    dias_restantes_trial: Optional[int] = None
    uso: UsoResponse


class AssinarRequest(BaseModel):
    """Pedido de contratação/upgrade feito pelo administrador da empresa."""

    plano_id: int


class AssinaturaAdminUpdate(BaseModel):
    """Ajuste manual de assinatura feito por administradores Focus."""

    plano_id: Optional[int] = None
    status: Optional[StatusAssinatura] = None
    trial_fim: Optional[datetime] = None
    periodo_fim: Optional[datetime] = None
