"""Serviço de autenticação e cadastro de usuários.

Responsável por montar os tokens JWT de acesso/refresh, validar credenciais
de login, controlar quem pode registrar novos usuários e criar o primeiro
administrador a partir das configurações da aplicação.
"""

import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_password
from app.model.empresa import Empresa
from app.model.usuario import Usuario
from app.schemas.auth_schema import CadastroRequest, OnboardingRequest, Token
from app.schemas.empresa_schema import EmpresaCreate
from app.schemas.usuario_schema import ConviteCreate, UsuarioCreate
from app.services import (
    auditoria_service,
    email_service,
    empresa_service,
    token_acesso_service,
    usuario_service,
)


def montar_tokens(usuario: Usuario) -> Token:
    """Gera o par de tokens JWT (acesso e refresh) para um usuário.

    Args:
        usuario: Instância do usuário autenticado.

    Returns:
        Um schema ``Token`` contendo access_token, refresh_token e o tempo de
        expiração do access token em segundos.

    Raises:
        Nenhuma exceção de negócio; falhas na geração dos tokens são propagadas.
    """
    settings = get_settings()
    return Token(
        # O subject do JWT é o ID do usuário; o perfil vai como claim extra
        # para permitir autorização sem consultar o banco a cada requisição.
        # ``ver`` espelha token_version: ao trocar senha ou desativar, o contador
        # é incrementado e todos os tokens emitidos antes deixam de funcionar.
        access_token=create_access_token(
            str(usuario.id),
            extra={"perfil": usuario.perfil, "ver": usuario.token_version},
        ),
        refresh_token=create_refresh_token(
            str(usuario.id), extra={"ver": usuario.token_version}
        ),
        # Converte o tempo de expiração de minutos para segundos.
        expires_in=settings.access_token_expire_minutes * 60,
    )


def login(db: Session, email: str, senha: str) -> Token:
    """Autentica um usuário por e-mail e senha e devolve os tokens.

    Args:
        db: Sessão do SQLAlchemy.
        email: E-mail informado no login.
        senha: Senha em texto plano informada no login.

    Returns:
        Um schema ``Token`` com os tokens JWT do usuário autenticado.

    Raises:
        HTTPException: 401 quando as credenciais são inválidas e 403 quando o
            usuário existe, mas está inativo.
    """
    # autenticar valida a senha contra o hash armazenado.
    usuario = usuario_service.autenticar(db, email, senha)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos",
        )
    if not usuario.ativo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo",
        )
    # Empresa inativa bloqueia o acesso de todos os seus usuários.
    empresa = db.get(Empresa, usuario.empresa_id) if usuario.empresa_id else None
    if empresa is not None and not empresa.ativo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Empresa inativa. Contate o administrador.",
        )
    try:
        auditoria_service.registrar_auditoria(
            db,
            usuario_id=usuario.id,
            acao="login",
            entidade="usuario",
            entidade_id=usuario.id,
            detalhes={"email": usuario.email},
        )
    except Exception:
        # Auditoria não deve bloquear o login.
        db.rollback()
    return montar_tokens(usuario)


def registrar(db: Session, dados: UsuarioCreate, criador: Usuario | None = None) -> Usuario:
    """Registra um novo usuário respeitando a regra do primeiro administrador.

    Enquanto não houver nenhum usuário no sistema, o primeiro cadastro pode ser
    feito sem autenticação e é forçado a perfil ``ADMIN``. Depois disso, apenas
    um administrador autenticado pode criar novos usuários.

    Args:
        db: Sessão do SQLAlchemy.
        dados: Dados do usuário a ser criado.
        criador: Usuário autenticado que está executando o cadastro (opcional).

    Returns:
        O usuário criado.

    Raises:
        HTTPException: 403 quando já existem usuários e o criador não é ADMIN.
    """
    # Verifica se o sistema já possui usuários cadastrados.
    total_usuarios = db.query(Usuario).count()
    if total_usuarios > 0:
        if criador is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="O cadastro inicial já foi realizado",
            )
        if criador.perfil != "ADMIN":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Somente administradores podem cadastrar novos usuários",
            )
    else:
        # Bootstrap: o primeiro usuário do sistema sempre nasce administrador.
        dados.perfil = "ADMIN"

    if criador is not None and (criador.tipo_acesso or "FOCUS") != "FOCUS":
        # Administrador de cliente não concede acesso interno Focus.
        dados.tipo_acesso = "CLIENTE"
        dados.empresa_id = criador.empresa_id
        dados.modulos_permitidos = None

    try:
        return usuario_service.criar_usuario(db, dados)
    except IntegrityError:
        # Duas requisições simultâneas podem passar pelo ``count() == 0``.
        # A constraint UNIQUE de e-mail decide a disputa: se outro processo já
        # criou o admin, devolvemos 409 em vez de derrubar a requisição com 500.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Administrador inicial já criado por outra requisição",
        )


def criar_admin_inicial(db: Session) -> None:
    """Cria o administrador inicial definido nas configurações, se necessário.

    A criação só ocorre quando e-mail e senha estão configurados e ainda não
    existe nenhum usuário no banco, evitando duplicidade em reinicializações.

    Args:
        db: Sessão do SQLAlchemy.

    Returns:
        ``None``.

    Raises:
        Erros de banco/criação são propagados pelo serviço de usuários.
    """
    settings = get_settings()
    # Sem credenciais configuradas não há bootstrap a fazer.
    if not settings.first_admin_email or not settings.first_admin_password:
        return
    # Se já existe qualquer usuário, o bootstrap já foi concluído.
    if db.query(Usuario).count() > 0:
        return
    dados = UsuarioCreate(
        nome_completo=settings.first_admin_nome,
        email=settings.first_admin_email,
        senha=settings.first_admin_password,
        perfil="ADMIN",
    )
    try:
        usuario_service.criar_usuario(db, dados)
    except IntegrityError:
        # Outra instância pode ter criado o admin entre o ``count()`` e o insert.
        # Nesse caso o bootstrap já foi concluído e o erro pode ser descartado.
        db.rollback()
        if db.query(Usuario).count() == 0:
            raise


def _link_acao(token: str, acao: str) -> str:
    """Monta o link do frontend para convite/reset de senha."""
    settings = get_settings()
    return f"{settings.frontend_url.rstrip('/')}/?acao={acao}&token={token}"


def _corpo_email(titulo: str, instrucao: str, link: str, validade: str) -> str:
    return (
        f"{titulo}\n\n"
        f"{instrucao}\n\n"
        f"{link}\n\n"
        f"Este link expira em {validade} e só pode ser usado uma vez. "
        "Se você não solicitou, ignore este e-mail."
    )


def solicitar_reset(db: Session, email: str) -> tuple[bool, str | None]:
    """Gera link de recuperação de senha (silencioso se o e-mail não existir).

    Retorna `(email_enviado, link)`. O link só deve ser exposto ao
    cliente fora de produção.
    """
    usuario = usuario_service.obter_usuario_por_email(db, email)
    if not usuario or not usuario.ativo:
        return False, None

    token = token_acesso_service.criar_token(
        db, usuario.id, "RESET_SENHA", timedelta(hours=1)
    )
    link = _link_acao(token, "reset")
    enviado = email_service.enviar_email(
        usuario.email,
        "Recuperação de senha - Librarium",
        _corpo_email(
            "Recuperação de senha",
            "Recebemos um pedido para redefinir sua senha. Acesse o link abaixo para criar uma nova:",
            link,
            "1 hora",
        ),
    )
    return enviado, link


def _definir_senha_por_token(db: Session, token: str, tipo: str, nova_senha: str) -> Usuario:
    """Consome o token e troca a senha do usuário na mesma transação."""
    registro = token_acesso_service.consumir_token(db, token, tipo)
    usuario = db.get(Usuario, registro.usuario_id)
    if not usuario or not usuario.ativo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conta indisponível",
        )
    usuario.senha_hash = hash_password(nova_senha)
    # Revoga tokens JWT antigos após a troca.
    usuario.token_version += 1
    usuario.deve_trocar_senha = False
    db.commit()
    db.refresh(usuario)
    return usuario


def resetar_senha(db: Session, token: str, nova_senha: str) -> Usuario:
    """Redefine a senha a partir do token de recuperação."""
    return _definir_senha_por_token(db, token, "RESET_SENHA", nova_senha)


def aceitar_convite(db: Session, token: str, nova_senha: str) -> Usuario:
    """Define a senha inicial a partir do token de convite."""
    return _definir_senha_por_token(db, token, "CONVITE", nova_senha)


def convidar_usuario(db: Session, dados: ConviteCreate) -> tuple[Usuario, bool, str]:
    """Cria um usuário sem senha conhecida e envia o convite por e-mail.

    A senha inicial é aleatória (ninguém a conhece); o usuário define a sua
    pelo link do convite, válido por 7 dias.
    """
    usuario = usuario_service.criar_usuario(
        db,
        UsuarioCreate(
            nome_completo=dados.nome_completo,
            email=dados.email,
            # Senha aleatória: o acesso só acontece depois do aceite do convite.
            senha=secrets.token_urlsafe(32),
            cargo=dados.cargo,
            perfil=dados.perfil,
            tipo_acesso=dados.tipo_acesso,
            modulos_permitidos=dados.modulos_permitidos,
            empresa_id=dados.empresa_id,
            setor_id=dados.setor_id,
        ),
    )
    usuario.deve_trocar_senha = True
    db.commit()
    db.refresh(usuario)

    token = token_acesso_service.criar_token(
        db, usuario.id, "CONVITE", timedelta(days=7)
    )
    link = _link_acao(token, "convite")
    enviado = email_service.enviar_email(
        usuario.email,
        "Convite - Librarium",
        _corpo_email(
            "Convite para o Librarium",
            "Você foi convidado a acessar o Librarium. Defina sua senha no link abaixo:",
            link,
            "7 dias",
        ),
    )
    return usuario, enviado, link


def onboarding(db: Session, dados: OnboardingRequest) -> tuple[Empresa, Usuario]:
    """Cria um novo workspace e seu primeiro administrador (self-service)."""
    empresa = empresa_service.criar_empresa(db, EmpresaCreate(nome=dados.empresa_nome))
    usuario = usuario_service.criar_usuario(
        db,
        UsuarioCreate(
            nome_completo=dados.nome_completo,
            email=dados.email,
            senha=dados.senha,
            perfil="ADMIN",
            tipo_acesso="CLIENTE",
            empresa_id=empresa.id,
        ),
    )
    return empresa, usuario


def cadastrar_usuario(db: Session, dados: CadastroRequest) -> Usuario:
    """Cria uma conta sem empresa (o vínculo é escolhido depois pelo usuário).

    O usuário entra como membro comum de perfil Cliente; ao escolher um
    workspace ou ter a entrada aprovada, o administrador da empresa ajusta o
    perfil.
    """
    if usuario_service.obter_usuario_por_email(db, dados.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe um usuário cadastrado com este e-mail",
        )
    usuario = Usuario(
        nome_completo=dados.nome_completo,
        email=dados.email,
        senha_hash=hash_password(dados.senha),
        perfil="MEMBRO",
        tipo_acesso="CLIENTE",
        empresa_id=None,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario
