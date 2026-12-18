"""Dependências compartilhadas do FastAPI.

Concentra a autenticação via JWT, a obtenção do usuário atual e as
verificações de perfil e de propriedade de recursos.
"""

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.core.tenant import definir_empresa
from app.database import get_db
from app.model.empresa import Empresa
from app.model.usuario import Usuario

TODOS_MODULOS = {
    "home",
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

MODULOS_INTERNOS_FOCUS = {"empresas", "mensalidades", "audit"}

# Módulos exclusivos de empresas clientes: o time interno Focus não os usa.
MODULOS_SO_CLIENTE = {"assinatura"}


def modulos_efetivos(usuario: Usuario) -> set[str]:
    """Retorna os módulos que o usuário pode acessar (default + override)."""
    tipo = getattr(usuario, "tipo_acesso", "FOCUS") or "FOCUS"
    perfil = getattr(usuario, "perfil", "MEMBRO")

    if usuario.modulos_permitidos:
        modulos = set(usuario.modulos_permitidos) | {"home"}
    elif perfil == "ADMIN" and tipo == "FOCUS":
        modulos = set(TODOS_MODULOS)
    elif perfil == "ADMIN":
        # Admin cliente: produto, sem módulos internos Focus
        modulos = {"home", "files", "calendar", "assinatura", "backlogs", "notebooks", "chatbots", "team"}
    else:
        # Membro (Focus ou Cliente): módulos operacionais básicos
        modulos = {"home", "files", "calendar", "backlogs", "notebooks", "chatbots"}

    # Separação: módulos internos Focus nunca são acessíveis para usuários CLIENTE
    # e módulos comerciais (assinatura) não aparecem para o time interno Focus.
    if tipo != "FOCUS":
        modulos -= MODULOS_INTERNOS_FOCUS
    else:
        modulos -= MODULOS_SO_CLIENTE
    return modulos


def pode_acessar_modulo(usuario: Usuario, modulo: str) -> bool:
    return modulo in modulos_efetivos(usuario)

# Esquemas OAuth2: um obrigatório para rotas protegidas e outro opcional
# para rotas que se comportam de forma diferente com ou sem autenticação.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")
oauth2_scheme_opcional = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)

CREDENCIAIS_INVALIDAS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Credenciais inválidas ou expiradas",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """Valida o token de acesso e retorna o usuário autenticado ativo."""
    try:
        payload = decode_token(token, tipo_esperado="access")
        usuario_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise CREDENCIAIS_INVALIDAS

    usuario = db.get(Usuario, usuario_id)
    if not usuario:
        raise CREDENCIAIS_INVALIDAS
    # Tokens emitidos antes de uma troca de senha/desativação carregam uma
    # versão diferente e são recusados. ``ver`` ausente equivale à versão 0,
    # mantendo compatibilidade com tokens emitidos antes dessa proteção.
    if payload.get("ver", 0) != usuario.token_version:
        raise CREDENCIAIS_INVALIDAS
    if not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Usuário inativo")
    _definir_empresa_da_requisicao(db, usuario)
    return usuario


def get_current_user_opcional(
    token: str | None = Depends(oauth2_scheme_opcional),
    db: Session = Depends(get_db),
) -> Usuario | None:
    """Retorna o usuário autenticado quando houver token válido, ou None."""
    if not token:
        return None
    try:
        payload = decode_token(token, tipo_esperado="access")
        usuario_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        return None

    usuario = db.get(Usuario, usuario_id)
    if not usuario or not usuario.ativo:
        return None
    # Mesma checagem de revogação da rota obrigatória: um token antigo não
    # pode elevar privilégios ao registrar um novo usuário, por exemplo.
    if payload.get("ver", 0) != usuario.token_version:
        return None
    _definir_empresa_da_requisicao(db, usuario)
    return usuario


def _definir_empresa_da_requisicao(db: Session, usuario: Usuario) -> None:
    """Ativa o isolamento por empresa na sessão da requisição.

    Usuário ainda sem empresa (recém-cadastrado) fica sem escopo de dados: só
    rotas de vínculo (onboarding) e o próprio perfil ficam acessíveis.
    """
    empresa_id = usuario.empresa_id
    if empresa_id is None:
        definir_empresa(db, None)
        return
    empresa = db.get(Empresa, empresa_id)
    if empresa is not None and not empresa.ativo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Empresa inativa. Contate o administrador.",
        )
    definir_empresa(db, empresa_id)


def ensure_vinculado(usuario: Usuario) -> None:
    """Impõe que o usuário já pertença a uma empresa.

    Contas recém-criadas escolhem entre entrar por convite ou criar o próprio
    workspace antes de acessar os dados.
    """
    if usuario.empresa_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vincule sua conta a uma empresa para acessar o sistema",
        )


def require_focus_admin(usuario: Usuario = Depends(get_current_user)) -> Usuario:
    """Exige um administrador interno da Focus (perfil ADMIN e acesso FOCUS)."""
    if usuario.perfil != "ADMIN" or (usuario.tipo_acesso or "FOCUS") != "FOCUS":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas administradores internos da Focus podem executar esta ação",
        )
    return usuario


def ensure_empresa_visivel(usuario: Usuario, empresa_id: int | None) -> None:
    """Restringe usuários de cliente aos registros da própria empresa.

    Administradores internos da Focus enxergam todas as empresas; qualquer
    outro usuário só acessa registros da empresa à qual pertence. Respondemos
    404 para não revelar a existência do recurso em outra empresa.
    """
    if (usuario.tipo_acesso or "FOCUS") == "FOCUS":
        return
    if empresa_id != usuario.empresa_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recurso não encontrado",
        )


def require_perfis(*perfis: str) -> Callable:
    """Cria uma dependência que exige que o usuário tenha um dos perfis informados."""

    def verificador(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        """Verifica se o perfil do usuário está entre os perfis permitidos."""
        ensure_vinculado(usuario)
        if usuario.perfil not in perfis:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não tem permissão para executar esta ação",
            )
        return usuario

    return verificador


def require_modulo(modulo: str) -> Callable:
    """Exige que o usuário autenticado tenha acesso ao módulo informado."""

    def verificador(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        ensure_vinculado(usuario)
        if not pode_acessar_modulo(usuario, modulo):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não tem permissão para acessar este módulo",
            )
        return usuario

    return verificador


def ensure_owner_or_admin(usuario: Usuario, proprietario_id: int | None) -> None:
    """Garante que o usuário seja administrador ou o proprietário do recurso."""
    if usuario.perfil != "ADMIN" and usuario.id != proprietario_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para acessar este recurso",
        )
