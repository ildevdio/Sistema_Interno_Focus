"""Schemas Pydantic de autenticação.

Agrupa os payloads de login, emissão/refresh de tokens JWT e troca de
senha. São usados pelos endpoints de autenticação para validar as
requisições e padronizar as respostas.
"""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


def validar_senha_forte(valor: str) -> str:
    """Exige que a senha tenha ao menos uma letra e um número."""
    if not any(c.isdigit() for c in valor) or not any(c.isalpha() for c in valor):
        raise ValueError("A senha deve conter letras e números")
    return valor


class LoginRequest(BaseModel):
    """Credenciais enviadas pelo usuário no login."""

    # E-mail validado quanto ao formato (EmailStr).
    email: EmailStr
    # Senha em texto puro, validada posteriormente na camada de serviço.
    senha: str


class Token(BaseModel):
    """Resposta padrão de autenticação bem-sucedida com os tokens emitidos."""

    # Token de acesso de curta duração usado nas requisições autenticadas.
    access_token: str
    # Token usado para renovar o access_token sem novo login.
    refresh_token: str
    # Esquema do token; por padrão "bearer" (OAuth2).
    token_type: str = "bearer"
    # Tempo de validade do access_token, em segundos.
    expires_in: int


class RefreshRequest(BaseModel):
    """Payload para renovar o token de acesso a partir do refresh token."""

    # Refresh token previamente emitido no login.
    refresh_token: str


class AlterarSenhaRequest(BaseModel):
    """Payload para troca de senha de um usuário autenticado."""

    # Senha atual, usada para confirmar a identidade antes da troca.
    senha_atual: str
    # Nova senha, exigindo entre 8 e 128 caracteres.
    nova_senha: str

    @field_validator("nova_senha")
    @classmethod
    def senha_forte(cls, valor: str) -> str:
        """Exige entre 8 e 128 caracteres, com ao menos uma letra e um número."""
        if len(valor) < 8:
            raise ValueError("A nova senha deve ter ao menos 8 caracteres")
        if len(valor) > 128:
            raise ValueError("A nova senha deve ter no máximo 128 caracteres")
        return validar_senha_forte(valor)


class EsqueciSenhaRequest(BaseModel):
    """E-mail informado na solicitação de recuperação de senha."""

    email: EmailStr


class TokenSenhaRequest(BaseModel):
    """Token de uso único + nova senha (reset ou aceite de convite)."""

    token: str = Field(min_length=10, max_length=200)
    nova_senha: str

    @field_validator("nova_senha")
    @classmethod
    def senha_forte(cls, valor: str) -> str:
        """Exige entre 8 e 128 caracteres, com ao menos uma letra e um número."""
        if len(valor) < 8:
            raise ValueError("A nova senha deve ter ao menos 8 caracteres")
        if len(valor) > 128:
            raise ValueError("A nova senha deve ter no máximo 128 caracteres")
        return validar_senha_forte(valor)


class OnboardingRequest(BaseModel):
    """Cadastro self-service de um novo workspace + primeiro administrador."""

    empresa_nome: str = Field(min_length=2, max_length=150)
    nome_completo: str = Field(min_length=2, max_length=150)
    email: EmailStr
    senha: str

    @field_validator("senha")
    @classmethod
    def senha_forte(cls, valor: str) -> str:
        """Aplica a mesma política de senha dos demais cadastros."""
        if len(valor) < 8:
            raise ValueError("A senha deve ter ao menos 8 caracteres")
        if len(valor) > 128:
            raise ValueError("A senha deve ter no máximo 128 caracteres")
        return validar_senha_forte(valor)


class OperacaoTokenResponse(BaseModel):
    """Resposta de operações que geram link de convite/reset.

    `link` só é preenchido fora de produção quando o SMTP não está
    configurado, para permitir testar o fluxo localmente.
    """

    mensagem: str
    email_enviado: bool = False
    link: Optional[str] = None


class CadastroRequest(BaseModel):
    """Cadastro self-service de uma conta (sem empresa).

    Depois do cadastro o usuário escolhe entre entrar por convite de uma
    empresa ou criar o próprio workspace.
    """

    nome_completo: str = Field(min_length=2, max_length=150)
    email: EmailStr
    senha: str

    @field_validator("senha")
    @classmethod
    def senha_forte(cls, valor: str) -> str:
        """Aplica a mesma política de senha dos demais cadastros."""
        if len(valor) < 8:
            raise ValueError("A senha deve ter ao menos 8 caracteres")
        if len(valor) > 128:
            raise ValueError("A senha deve ter no máximo 128 caracteres")
        return validar_senha_forte(valor)
