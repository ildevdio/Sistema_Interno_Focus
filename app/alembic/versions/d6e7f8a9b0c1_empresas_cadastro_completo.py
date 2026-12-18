"""cadastro completo de empresas (dados cadastrais e endereco)

Revision ID: d6e7f8a9b0c1
Revises: c4d5e6f7a8b9
Create Date: 2026-12-18 09:00:00.000000

Adiciona à tabela ``empresas`` os dados usados na tela de cadastro do painel
interno Focus: CNPJ, slug, slogan e endereço. O slug das empresas existentes é
preenchido automaticamente (a empresa padrão vira "focus"), e índices únicos
protegem slug e CNPJ contra duplicidade.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd6e7f8a9b0c1'
down_revision: Union[str, Sequence[str], None] = 'c4d5e6f7a8b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('empresas', sa.Column('slug', sa.String(length=80), nullable=True))
    op.add_column('empresas', sa.Column('cnpj', sa.String(length=14), nullable=True))
    op.add_column('empresas', sa.Column('slogan', sa.String(length=255), nullable=True))
    op.add_column('empresas', sa.Column('cep', sa.String(length=8), nullable=True))
    op.add_column('empresas', sa.Column('logradouro', sa.String(length=255), nullable=True))
    op.add_column('empresas', sa.Column('numero', sa.String(length=20), nullable=True))
    op.add_column('empresas', sa.Column('bairro', sa.String(length=120), nullable=True))
    op.add_column('empresas', sa.Column('cidade', sa.String(length=120), nullable=True))
    op.add_column('empresas', sa.Column('estado', sa.String(length=2), nullable=True))

    # Preenche o slug das empresas já existentes: a padrão vira "focus" e as
    # demais recebem "empresa-<id>" (suficiente para satisfazer o índice único).
    op.execute("UPDATE empresas SET slug = 'focus' WHERE id = 1 AND slug IS NULL")
    op.execute("UPDATE empresas SET slug = 'empresa-' || id WHERE slug IS NULL")

    op.create_index(op.f('ix_empresas_slug'), 'empresas', ['slug'], unique=True)
    op.create_index(op.f('ix_empresas_cnpj'), 'empresas', ['cnpj'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_empresas_cnpj'), table_name='empresas')
    op.drop_index(op.f('ix_empresas_slug'), table_name='empresas')
    op.drop_column('empresas', 'estado')
    op.drop_column('empresas', 'cidade')
    op.drop_column('empresas', 'bairro')
    op.drop_column('empresas', 'numero')
    op.drop_column('empresas', 'logradouro')
    op.drop_column('empresas', 'cep')
    op.drop_column('empresas', 'slogan')
    op.drop_column('empresas', 'cnpj')
    op.drop_column('empresas', 'slug')
