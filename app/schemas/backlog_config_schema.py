"""Schemas da configuração de Sessões do backlog.

Cobre tipos de item, etapas do kanban, campos extras do formulário e as
sessões nomeadas que viram abas na interface.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.partial import PartialUpdate

# Tipos de campo extra aceitos no formulário de item.
TipoCampoBacklog = Literal["TEXTO", "NUMERO", "DATA", "SELECAO", "CHECKBOX"]


class _NomeavelBase(BaseModel):
    """Campos comuns às entidades de configuração nomeadas."""

    nome: str = Field(min_length=1, max_length=60)
    cor: Optional[str] = Field(default=None, max_length=20)
    ordem: int = Field(default=0, ge=0)
    ativo: bool = True


class _NomeavelUpdate(PartialUpdate):
    """Atualização parcial das entidades de configuração nomeadas."""

    campos_limpaveis = frozenset({"cor"})

    nome: Optional[str] = Field(default=None, min_length=1, max_length=60)
    cor: Optional[str] = Field(default=None, max_length=20)
    ordem: Optional[int] = Field(default=None, ge=0)
    ativo: Optional[bool] = None


class _NomeavelResponse(BaseModel):
    """Resposta comum das entidades de configuração nomeadas."""

    id: int
    nome: str
    cor: Optional[str] = None
    ordem: int
    ativo: bool

    model_config = ConfigDict(from_attributes=True)


# ---- Tipos de item ----


class BacklogTipoCreate(_NomeavelBase):
    """Payload de criação de um tipo de item."""


class BacklogTipoUpdate(_NomeavelUpdate):
    """Payload de atualização parcial de um tipo de item."""


class BacklogTipoResponse(_NomeavelResponse):
    """Tipo de item configurado."""


# ---- Etapas do kanban ----


class BacklogEtapaCreate(_NomeavelBase):
    """Payload de criação de uma etapa do kanban."""


class BacklogEtapaUpdate(_NomeavelUpdate):
    """Payload de atualização parcial de uma etapa."""


class BacklogEtapaResponse(_NomeavelResponse):
    """Etapa do kanban configurada."""


# ---- Campos extras ----


class BacklogCampoCreate(BaseModel):
    """Payload de criação de um campo extra do formulário de item."""

    nome: str = Field(min_length=1, max_length=60)
    tipo_campo: TipoCampoBacklog = "TEXTO"
    opcoes: Optional[list[str]] = None
    obrigatorio: bool = False
    ordem: int = Field(default=0, ge=0)
    ativo: bool = True

    @field_validator("opcoes")
    @classmethod
    def limpar_opcoes(cls, valores: list[str] | None) -> list[str] | None:
        """Remove opções vazias e duplicadas, preservando a ordem."""
        if valores is None:
            return None
        return list(dict.fromkeys(valor.strip() for valor in valores if valor.strip()))


class BacklogCampoUpdate(PartialUpdate):
    """Payload de atualização parcial de um campo extra."""

    campos_limpaveis = frozenset({"opcoes"})

    nome: Optional[str] = Field(default=None, min_length=1, max_length=60)
    tipo_campo: Optional[TipoCampoBacklog] = None
    opcoes: Optional[list[str]] = None
    obrigatorio: Optional[bool] = None
    ordem: Optional[int] = Field(default=None, ge=0)
    ativo: Optional[bool] = None


class BacklogCampoResponse(BaseModel):
    """Campo extra configurado."""

    id: int
    nome: str
    tipo_campo: TipoCampoBacklog
    opcoes: Optional[list[str]] = None
    obrigatorio: bool
    ordem: int
    ativo: bool

    model_config = ConfigDict(from_attributes=True)


# ---- Sessões kanban ----


class BacklogSessaoCreate(BaseModel):
    """Payload de criação de uma sessão kanban."""

    nome: str = Field(min_length=1, max_length=80)
    descricao: Optional[str] = Field(default=None, max_length=255)
    ordem: int = Field(default=0, ge=0)
    ativa: bool = True


class BacklogSessaoUpdate(PartialUpdate):
    """Payload de atualização parcial de uma sessão."""

    campos_limpaveis = frozenset({"descricao"})

    nome: Optional[str] = Field(default=None, min_length=1, max_length=80)
    descricao: Optional[str] = Field(default=None, max_length=255)
    ordem: Optional[int] = Field(default=None, ge=0)
    ativa: Optional[bool] = None


class BacklogSessaoResponse(BaseModel):
    """Sessão kanban cadastrada."""

    id: int
    nome: str
    descricao: Optional[str] = None
    ordem: int
    ativa: bool
    data_criacao: Optional[datetime] = None
    criador_id: int
    total_itens: int = 0

    model_config = ConfigDict(from_attributes=True)
