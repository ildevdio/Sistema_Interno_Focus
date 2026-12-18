"""Serviço de empresas (workspaces).

Centraliza o cadastro completo de empresas (com slug automático), a consulta,
a atualização, a exclusão protegida e a resolução da empresa padrão usada em
bootstrap e em dados legados sem vínculo.
"""

import re
import unicodedata

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.model.empresa import Empresa
from app.schemas.empresa_schema import EmpresaCreate

# Campos de texto aceitos no cadastro (além de nome/ativo/slug).
CAMPOS_CADASTRO = (
    "cnpj",
    "slogan",
    "cep",
    "logradouro",
    "numero",
    "bairro",
    "cidade",
    "estado",
)


def obter_empresa(db: Session, empresa_id: int) -> Empresa | None:
    """Busca uma empresa pelo identificador."""
    return db.get(Empresa, empresa_id)


def obter_empresa_padrao(db: Session) -> Empresa:
    """Retorna a primeira empresa cadastrada, criando a empresa Focus se vazio.

    É usada no bootstrap (sem usuário autenticado) e como fallback para
    registros legados criados antes do isolamento multiempresa.
    """
    empresa = db.query(Empresa).order_by(Empresa.id).first()
    if empresa is None:
        empresa = Empresa(nome="Focus Solutions", slug="focus")
        db.add(empresa)
        db.commit()
        db.refresh(empresa)
    elif not empresa.slug:
        empresa.slug = _gerar_slug_unico(db, empresa.nome, ignorar_id=empresa.id)
        db.commit()
        db.refresh(empresa)
    return empresa


def listar_empresas(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    busca: str | None = None,
    ativo: bool | None = None,
):
    """Lista empresas com busca textual (nome/CNPJ/slug), filtro e paginação."""
    from app.services.common_service import montar_pagina, paginar

    query = db.query(Empresa)
    if busca:
        termo = f"%{busca.strip()}%"
        query = query.filter(
            Empresa.nome.ilike(termo)
            | Empresa.cnpj.ilike(termo)
            | Empresa.slug.ilike(termo)
        )
    if ativo is not None:
        query = query.filter(Empresa.ativo == ativo)
    query = query.order_by(Empresa.nome)
    items, total = paginar(query, skip, limit)
    return montar_pagina(items, total, skip, limit)


def _slugificar(texto: str) -> str:
    """Gera um slug ASCII a partir do nome (sem acentos, minúsculo, com hífens)."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in normalizado if not unicodedata.combining(c))
    slug = re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")
    return slug or "empresa"


def _gerar_slug_unico(db: Session, nome: str, ignorar_id: int | None = None) -> str:
    """Gera um slug único para o nome, sufixando -2, -3... em caso de colisão."""
    base = _slugificar(nome)
    candidato = base
    contador = 2
    while True:
        query = db.query(Empresa).filter(Empresa.slug == candidato)
        if ignorar_id is not None:
            query = query.filter(Empresa.id != ignorar_id)
        if query.first() is None:
            return candidato
        candidato = f"{base}-{contador}"
        contador += 1


def _normalizar_textos(dados: dict) -> dict:
    """Remove espaços das pontas e converte textos vazios em None."""
    normalizado = {}
    for campo, valor in dados.items():
        if isinstance(valor, str):
            valor = valor.strip() or None
        normalizado[campo] = valor
    return normalizado


def criar_empresa(db: Session, dados: EmpresaCreate) -> Empresa:
    """Cria uma nova empresa/workspace com slug derivado do nome e trial."""
    from app.services import assinatura_service

    nome = dados.nome.strip()
    empresa = Empresa(
        nome=nome,
        slug=_gerar_slug_unico(db, nome),
        ativo=dados.ativo,
        **{campo: getattr(dados, campo) for campo in CAMPOS_CADASTRO},
    )
    db.add(empresa)
    db.commit()
    db.refresh(empresa)
    # Toda empresa nova começa com trial de 14 dias no primeiro plano pago.
    assinatura_service.iniciar_trial(db, empresa.id)
    return empresa


def atualizar_empresa(db: Session, empresa: Empresa, dados: dict) -> Empresa:
    """Atualiza parcialmente uma empresa, mantendo o slug coerente com o nome."""
    dados = _normalizar_textos(dados)

    if "nome" in dados:
        if dados["nome"] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="O nome da empresa não pode ficar vazio",
            )
        if dados["nome"] != empresa.nome:
            # O slug acompanha o nome enquanto não houver uso externo fixo.
            dados["slug"] = _gerar_slug_unico(db, dados["nome"], ignorar_id=empresa.id)

    for campo, valor in dados.items():
        setattr(empresa, campo, valor)
    db.commit()
    db.refresh(empresa)
    return empresa


def deletar_empresa(db: Session, empresa: Empresa) -> None:
    """Exclui uma empresa vazia (sem usuários) e nunca a empresa padrão.

    Raises:
        HTTPException: 400 para a empresa padrão/única; 409 quando há
            usuários vinculados.
    """
    if empresa.id == 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A empresa padrão não pode ser excluída",
        )
    if db.query(Empresa).count() <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="É necessário manter ao menos uma empresa cadastrada",
        )
    total_usuarios = db.execute(
        # SQL direto: o filtro automático de empresa da sessão não se aplica
        # aqui, então enxergamos usuários de qualquer empresa.
        text("SELECT COUNT(*) FROM usuarios WHERE empresa_id = :empresa_id"),
        {"empresa_id": empresa.id},
    ).scalar_one()
    if total_usuarios:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Existem usuários vinculados a esta empresa; "
                "desative-a ou mova os usuários antes de excluir"
            ),
        )
    # Remove a assinatura junto: no SQLite o ON DELETE CASCADE não é aplicado
    # por padrão e o id da empresa pode ser reutilizado depois.
    from app.model.assinatura import Assinatura

    db.query(Assinatura).filter(Assinatura.empresa_id == empresa.id).delete()
    db.delete(empresa)
    db.commit()
