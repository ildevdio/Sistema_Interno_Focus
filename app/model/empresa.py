"""Modelo ORM de empresas (workspaces) do Librarium.

Cada empresa e um espaco isolado de dados: usuarios pertencem a uma empresa e
todos os registros das tabelas de dados carregam ``empresa_id``, aplicado
automaticamente pela camada de sessao (``app.core.tenant``).

Alem do nome, a empresa guarda dados cadastrais (CNPJ, slug, slogan) e o
endereco, usados na tela de cadastro de empresas do painel interno Focus.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from app.database import Base


class Empresa(Base):
    """Representa uma empresa/workspace que usa o sistema."""

    __tablename__ = "empresas"

    id = Column(Integer, primary_key=True, index=True)
    # Nome exibido da empresa/workspace.
    nome = Column(String(150), nullable=False)
    # Identificador curto e único, derivado do nome (usado em URLs/relatórios).
    slug = Column(String(80), nullable=True, unique=True, index=True)
    # CNPJ somente com dígitos (14); unicidade evitada de duplicar empresas.
    cnpj = Column(String(14), nullable=True, unique=True, index=True)
    # Frase curta de apresentação da empresa.
    slogan = Column(String(255), nullable=True)

    # ---- Endereço ----
    cep = Column(String(8), nullable=True)
    logradouro = Column(String(255), nullable=True)
    numero = Column(String(20), nullable=True)
    bairro = Column(String(120), nullable=True)
    cidade = Column(String(120), nullable=True)
    estado = Column(String(2), nullable=True)

    # Empresa inativa nao pode mais ser usada para login de novos usuarios.
    ativo = Column(Boolean, default=True, nullable=False)
    data_criacao = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
