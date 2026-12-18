"""Tokens de uso único para convites e recuperação de senha.

O valor bruto do token nunca é persistido: guarda-se apenas o hash SHA-256.
Cada solicitação invalida os tokens anteriores do mesmo tipo, e cada token só
pode ser consumido uma vez.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.model.token_acesso import TokenAcesso

TIPOS = {"CONVITE", "RESET_SENHA"}


def _hash(token: str) -> str:
    """Retorna o hash SHA-256 (hex) do token bruto."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _utc(valor: datetime) -> datetime:
    """Normaliza datas para UTC (SQLite devolve datetimes sem timezone)."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor.astimezone(timezone.utc)


def criar_token(db: Session, usuario_id: int, tipo: str, validade: timedelta) -> str:
    """Cria um token de uso único e devolve o valor bruto (vai no link)."""
    if tipo not in TIPOS:
        raise ValueError(f"Tipo de token inválido: {tipo}")

    agora = datetime.now(timezone.utc)
    # Invalida tokens anteriores ainda abertos do mesmo tipo para este usuário.
    db.query(TokenAcesso).filter(
        TokenAcesso.usuario_id == usuario_id,
        TokenAcesso.tipo == tipo,
        TokenAcesso.usado_em.is_(None),
    ).update({TokenAcesso.usado_em: agora}, synchronize_session=False)

    bruto = secrets.token_urlsafe(32)
    db.add(
        TokenAcesso(
            usuario_id=usuario_id,
            tipo=tipo,
            token_hash=_hash(bruto),
            expira_em=agora + validade,
        )
    )
    db.commit()
    return bruto


def consumir_token(db: Session, token: str, tipo: str) -> TokenAcesso:
    """Valida um token (existência, tipo, validade e uso único) e o marca usado.

    O commit fica a cargo do chamador, junto com a alteração de senha, para que
    tudo aconteça na mesma transação.
    """
    registro = (
        db.query(TokenAcesso)
        .filter(TokenAcesso.token_hash == _hash(token), TokenAcesso.tipo == tipo)
        .first()
    )
    if registro is None or registro.usado_em is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token inválido ou já utilizado",
        )
    if _utc(registro.expira_em) < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token expirado. Solicite um novo.",
        )
    registro.usado_em = datetime.now(timezone.utc)
    db.flush()
    return registro
