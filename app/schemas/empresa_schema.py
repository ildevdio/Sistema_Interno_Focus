"""Schemas Pydantic de empresas (workspaces).

Cobre o cadastro completo usado no painel interno Focus: dados cadastrais
(nome, CNPJ, slogan) e endereço. CNPJ e CEP são normalizados para somente
dígitos; o estado vira a sigla de duas letras em maiúsculas.
"""

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.partial import PartialUpdate


def _somente_digitos(valor: str) -> str:
    """Remove máscara (pontos, barras, traços) deixando apenas dígitos."""
    return re.sub(r"\D", "", valor)


def _validar_cnpj(valor: str | None) -> str | None:
    """Normaliza o CNPJ para 14 dígitos, quando informado."""
    if valor is None:
        return None
    digitos = _somente_digitos(valor)
    if len(digitos) != 14:
        raise ValueError("CNPJ deve conter 14 dígitos")
    return digitos


def _validar_cep(valor: str | None) -> str | None:
    """Normaliza o CEP para 8 dígitos, quando informado."""
    if valor is None:
        return None
    digitos = _somente_digitos(valor)
    if len(digitos) != 8:
        raise ValueError("CEP deve conter 8 dígitos")
    return digitos


def _normalizar_estado(valor: str | None) -> str | None:
    """Converte o estado para a sigla de 2 letras em maiúsculas."""
    if valor is None:
        return None
    sigla = valor.strip().upper()
    if len(sigla) != 2:
        raise ValueError("Estado deve ser a sigla com 2 letras (ex.: SP)")
    return sigla


class EmpresaCreate(BaseModel):
    """Payload de criação de uma empresa."""

    nome: str = Field(min_length=2, max_length=150)
    cnpj: Optional[str] = Field(default=None, max_length=18)
    slogan: Optional[str] = Field(default=None, max_length=255)
    cep: Optional[str] = Field(default=None, max_length=9)
    logradouro: Optional[str] = Field(default=None, max_length=255)
    numero: Optional[str] = Field(default=None, max_length=20)
    bairro: Optional[str] = Field(default=None, max_length=120)
    cidade: Optional[str] = Field(default=None, max_length=120)
    estado: Optional[str] = Field(default=None, max_length=2)
    ativo: bool = True

    @field_validator("cnpj")
    @classmethod
    def validar_cnpj(cls, valor: str | None) -> str | None:
        return _validar_cnpj(valor)

    @field_validator("cep")
    @classmethod
    def validar_cep(cls, valor: str | None) -> str | None:
        return _validar_cep(valor)

    @field_validator("estado")
    @classmethod
    def normalizar_estado(cls, valor: str | None) -> str | None:
        return _normalizar_estado(valor)


class EmpresaUpdate(PartialUpdate):
    """Payload de atualização parcial de uma empresa."""

    # Campos de texto opcionais podem ser limpos enviando "" ou null.
    campos_limpaveis = frozenset(
        {"cnpj", "slogan", "cep", "logradouro", "numero", "bairro", "cidade", "estado"}
    )

    nome: Optional[str] = Field(default=None, min_length=2, max_length=150)
    cnpj: Optional[str] = Field(default=None, max_length=18)
    slogan: Optional[str] = Field(default=None, max_length=255)
    cep: Optional[str] = Field(default=None, max_length=9)
    logradouro: Optional[str] = Field(default=None, max_length=255)
    numero: Optional[str] = Field(default=None, max_length=20)
    bairro: Optional[str] = Field(default=None, max_length=120)
    cidade: Optional[str] = Field(default=None, max_length=120)
    estado: Optional[str] = Field(default=None, max_length=2)
    ativo: Optional[bool] = None

    @field_validator("cnpj")
    @classmethod
    def validar_cnpj(cls, valor: str | None) -> str | None:
        return _validar_cnpj(valor)

    @field_validator("cep")
    @classmethod
    def validar_cep(cls, valor: str | None) -> str | None:
        return _validar_cep(valor)

    @field_validator("estado")
    @classmethod
    def normalizar_estado(cls, valor: str | None) -> str | None:
        return _normalizar_estado(valor)


class EmpresaResponse(BaseModel):
    """Dados de uma empresa retornados pela API."""

    id: int
    nome: str
    slug: Optional[str] = None
    cnpj: Optional[str] = None
    slogan: Optional[str] = None
    cep: Optional[str] = None
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    ativo: bool
    data_criacao: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
