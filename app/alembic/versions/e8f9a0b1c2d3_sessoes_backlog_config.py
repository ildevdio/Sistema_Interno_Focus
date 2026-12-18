"""configuracao de sessoes do backlog (tipos, etapas, campos e sessoes)

Revision ID: e8f9a0b1c2d3
Revises: d6e7f8a9b0c1, e7f8a9b0c1d2
Create Date: 2026-12-18 11:00:00.000000

Revisão de merge: duas migrações nasceram em paralelo a partir de
``d6e7f8a9b0c1`` (cadastro de empresas e planos/assinaturas). Esta unifica os
heads e adiciona as tabelas de configuração por empresa usadas pela categoria
Sessões (tipos de item, etapas do kanban, campos extras e sessões nomeadas),
vincula os itens à sessão e guarda os valores dos campos extras em JSON.
Tipos e etapas históricos são semeados para cada empresa existente.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e8f9a0b1c2d3'
down_revision: Union[str, Sequence[str], None] = ('d6e7f8a9b0c1', 'e7f8a9b0c1d2')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Valores históricos semeados em cada empresa existente.
TIPOS_PADRAO = ('FEATURE', 'BUG', 'MELHORIA', 'INFRA', 'OUTRO')
ETAPAS_PADRAO = ('PENDENTE', 'EM_ANDAMENTO', 'CONCLUIDO')


def _criar_tabela_config(nome: str, colunas_extra: list) -> None:
    """Cria uma tabela de configuração com id/empresa_id/ordem/ativo comuns."""
    op.create_table(
        nome,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('empresa_id', sa.Integer(), nullable=True),
        *colunas_extra,
        sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('ativo', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f(f'ix_{nome}_id'), nome, ['id'], unique=False)
    op.create_index(op.f(f'ix_{nome}_empresa_id'), nome, ['empresa_id'], unique=False)


def upgrade() -> None:
    _criar_tabela_config(
        'backlog_tipos',
        [
            sa.Column('nome', sa.String(length=60), nullable=False),
            sa.Column('cor', sa.String(length=20), nullable=True),
        ],
    )
    _criar_tabela_config(
        'backlog_etapas',
        [
            sa.Column('nome', sa.String(length=60), nullable=False),
            sa.Column('cor', sa.String(length=20), nullable=True),
        ],
    )
    _criar_tabela_config(
        'backlog_campos',
        [
            sa.Column('nome', sa.String(length=60), nullable=False),
            sa.Column('tipo_campo', sa.String(length=20), nullable=False, server_default='TEXTO'),
            sa.Column('opcoes', sa.JSON(), nullable=True),
            sa.Column('obrigatorio', sa.Boolean(), nullable=False, server_default=sa.false()),
        ],
    )
    op.create_table(
        'backlog_sessoes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('empresa_id', sa.Integer(), nullable=True),
        sa.Column('nome', sa.String(length=80), nullable=False),
        sa.Column('descricao', sa.String(length=255), nullable=True),
        sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('ativa', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('data_criacao', sa.DateTime(timezone=True), nullable=True),
        sa.Column('criador_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['criador_id'], ['usuarios.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_backlog_sessoes_id'), 'backlog_sessoes', ['id'], unique=False)
    op.create_index(
        op.f('ix_backlog_sessoes_empresa_id'), 'backlog_sessoes', ['empresa_id'], unique=False
    )

    # Vínculo dos itens com a sessão e valores dos campos extras.
    op.add_column('items_backlog', sa.Column('sessao_id', sa.Integer(), nullable=True))
    op.add_column('items_backlog', sa.Column('campos_extras', sa.JSON(), nullable=True))
    op.create_foreign_key(
        'fk_items_backlog_sessao_id',
        'items_backlog',
        'backlog_sessoes',
        ['sessao_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(
        op.f('ix_items_backlog_sessao_id'), 'items_backlog', ['sessao_id'], unique=False
    )

    # Semeia os valores históricos para cada empresa existente.
    for ordem, nome in enumerate(TIPOS_PADRAO, start=1):
        op.execute(
            "INSERT INTO backlog_tipos (empresa_id, nome, ordem, ativo) "
            f"SELECT id, '{nome}', {ordem}, true FROM empresas"
        )
    for ordem, nome in enumerate(ETAPAS_PADRAO, start=1):
        op.execute(
            "INSERT INTO backlog_etapas (empresa_id, nome, ordem, ativo) "
            f"SELECT id, '{nome}', {ordem}, true FROM empresas"
        )


def downgrade() -> None:
    op.drop_index(op.f('ix_items_backlog_sessao_id'), table_name='items_backlog')
    op.drop_constraint('fk_items_backlog_sessao_id', 'items_backlog', type_='foreignkey')
    op.drop_column('items_backlog', 'campos_extras')
    op.drop_column('items_backlog', 'sessao_id')

    op.drop_index(op.f('ix_backlog_sessoes_empresa_id'), table_name='backlog_sessoes')
    op.drop_index(op.f('ix_backlog_sessoes_id'), table_name='backlog_sessoes')
    op.drop_table('backlog_sessoes')

    for nome in ('backlog_campos', 'backlog_etapas', 'backlog_tipos'):
        op.drop_index(op.f(f'ix_{nome}_empresa_id'), table_name=nome)
        op.drop_index(op.f(f'ix_{nome}_id'), table_name=nome)
        op.drop_table(nome)
