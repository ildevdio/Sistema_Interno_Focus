"""Schemas Pydantic de usuários.

Define os perfis aceitos e os modelos de usuário para criação, resposta,
versão resumida (usada em relacionamentos), atualização administrativa e
autoedição de perfil. Inclui a validação de força mínima da senha.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.auth_schema import validar_senha_forte
from app.schemas.partial import PartialUpdate

# Perfis de acesso possíveis: administrador ou membro comum.
Perfil = Literal["ADMIN", "MEMBRO"]
TipoAcesso = Literal["FOCUS", "CLIENTE"]

MODULOS_VALIDOS = {
    "home",
    "assinatura",
    "files",
    "calendar",
    "empresas",
    "mensalidades",
    "backlogs",
    "notebooks",
    "chatbots",
    "team",
    "audit",
}


def normalizar_modulos(modulos: list[str] | None) -> list[str] | None:
    """Normaliza/valida a lista de módulos permitidos."""
    if modulos is None:
        return None
    limpos: list[str] = []
    for m in modulos:
        if m not in MODULOS_VALIDOS:
            raise ValueError(f"Módulo inválido: {m}")
        if m not in limpos:
            limpos.append(m)
    if "home" not in limpos:
        limpos.insert(0, "home")
    return limpos


class UsuarioBase(BaseModel):
    """Campos comuns de um usuário, reaproveitados na criação."""

    # Nome completo, entre 2 e 150 caracteres.
    nome_completo: str = Field(min_length=2, max_length=150)
    # E-mail validado quanto ao formato.
    email: EmailStr
    # Cargo/função opcional, até 100 caracteres.
    cargo: Optional[str] = Field(default=None, max_length=100)
    # Perfil de acesso; padrão "MEMBRO".
    perfil: Perfil = "MEMBRO"
    # Tipo de acesso: colaborador interno Focus ou cliente.
    tipo_acesso: TipoAcesso = "FOCUS"
    # Empresa/workspace do usuário; quando omitida, usa a do criador.
    empresa_id: Optional[int] = None
    # Módulos permitidos (override). Nulo = padrão do perfil/tipo.
    modulos_permitidos: Optional[list[str]] = None
    # Setor ao qual o usuário pertence (chave estrangeira); opcional.
    setor_id: Optional[int] = None

    @field_validator("modulos_permitidos")
    @classmethod
    def validar_modulos(cls, valor: list[str] | None) -> list[str] | None:
        return normalizar_modulos(valor)


class UsuarioCreate(UsuarioBase):
    """Payload de entrada para criação de um usuário.

    Herda todos os campos de ``UsuarioBase`` e adiciona a senha.
    """

    # Senha, entre 8 e 128 caracteres (validada pelo método abaixo).
    senha: str

    @field_validator("senha")
    @classmethod
    def senha_forte(cls, valor: str) -> str:
        """Exige entre 8 e 128 caracteres, com ao menos uma letra e um número."""
        if len(valor) < 8:
            raise ValueError("A senha deve ter ao menos 8 caracteres")
        if len(valor) > 128:
            raise ValueError("A senha deve ter no máximo 128 caracteres")
        return validar_senha_forte(valor)


class UsuarioResponse(BaseModel):
    """Modelo de saída com os dados de um usuário."""

    id: int
    nome_completo: str
    email: EmailStr
    cargo: Optional[str] = None
    perfil: Perfil
    tipo_acesso: TipoAcesso = "FOCUS"
    modulos_permitidos: Optional[list[str]] = None
    empresa_id: Optional[int] = None
    # Indica se o usuário está ativo no sistema.
    ativo: bool
    # Força a troca de senha no próximo acesso (convites).
    deve_trocar_senha: bool = False
    # Treinamento guiado do primeiro acesso concluído.
    onboarding_concluido: bool = False
    # Data/hora de cadastro.
    data_cadastro: datetime
    setor_id: Optional[int] = None

    # MIGRAÇÃO PYDANTIC V2: ``class Config`` substituído por ``model_config``.
    # Mantém a conversão de objetos ``Usuario`` em respostas sem avisos de
    # depreciação; a versão resumida logo abaixo usa a mesma configuração.
    model_config = ConfigDict(from_attributes=True)


class UsuarioResumo(BaseModel):
    """Versão resumida de usuário, usada em relacionamentos.

    Ex.: participantes de reuniões, autores de registros. Contém apenas
    os dados básicos necessários para identificação.
    """

    id: int
    nome_completo: str
    email: EmailStr
    perfil: Perfil
    tipo_acesso: TipoAcesso = "FOCUS"
    empresa_id: Optional[int] = None

    # MIGRAÇÃO PYDANTIC V2: ``class Config`` substituído por ``model_config``.
    # A conversão de objetos ``Usuario`` em respostas continua funcionando
    # (agora sem avisos de depreciação), inclusive em relacionamentos.
    model_config = ConfigDict(from_attributes=True)


class UsuarioUpdate(PartialUpdate):
    """Payload de atualização parcial de usuário (visão administrativa).

    Permite alterar dados básicos e ``perfil``. Ativação/desativação é feita
    pelos endpoints específicos.
    """

    # Cargo e setor são nullable no modelo; nome, e-mail e perfil não.
    campos_limpaveis = frozenset({"cargo", "setor_id", "modulos_permitidos"})

    nome_completo: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    cargo: Optional[str] = Field(default=None, max_length=100)
    perfil: Optional[Perfil] = None
    tipo_acesso: Optional[TipoAcesso] = None
    modulos_permitidos: Optional[list[str]] = None
    empresa_id: Optional[int] = None
    setor_id: Optional[int] = None

    @field_validator("modulos_permitidos")
    @classmethod
    def validar_modulos(cls, valor: list[str] | None) -> list[str] | None:
        return normalizar_modulos(valor)


class UsuarioSelfUpdate(PartialUpdate):
    """Payload de autoedição de perfil.

    Restringe os campos que o próprio usuário pode alterar: apenas nome e
    cargo. Campos sensíveis (perfil, ativo, setor) ficam fora deste schema.
    """

    # Na autoedição somente ``cargo`` pode ser removido; nome é obrigatório.
    campos_limpaveis = frozenset({"cargo"})

    nome_completo: Optional[str] = Field(default=None, min_length=2, max_length=150)
    cargo: Optional[str] = Field(default=None, max_length=100)


class ConviteCreate(BaseModel):
    """Payload de convite de um novo usuário (sem senha inicial).

    A senha é gerada aleatoriamente e o usuário define a sua pelo link do
    e-mail de convite.
    """

    nome_completo: str = Field(min_length=2, max_length=150)
    email: EmailStr
    cargo: Optional[str] = Field(default=None, max_length=100)
    perfil: Perfil = "MEMBRO"
    tipo_acesso: TipoAcesso = "FOCUS"
    modulos_permitidos: Optional[list[str]] = None
    empresa_id: Optional[int] = None
    setor_id: Optional[int] = None

    @field_validator("modulos_permitidos")
    @classmethod
    def validar_modulos(cls, valor: list[str] | None) -> list[str] | None:
        return normalizar_modulos(valor)


class ConviteResponse(BaseModel):
    """Usuário convidado + status do envio do e-mail."""

    usuario: UsuarioResponse
    email_enviado: bool = False
    # Link do convite, preenchido apenas fora de produção.
    link: Optional[str] = None
