"""cria empresas e isolamento multiempresa

Revision ID: b3c4d5e6f7a8
Revises: a7c1d2e3f4b5
Create Date: 2026-03-14 10:00:00.000000

Cria a tabela ``empresas``, insere a empresa padrão "Focus Solutions" (id 1) e
adiciona ``empresa_id`` às tabelas de dados, preenchendo os registros legados
com a empresa padrão. O filtro por empresa é aplicado pela camada de sessão
(``app.core.tenant``); as colunas ficam sem FK física para manter a migração
compatível com SQLite e PostgreSQL.
"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b3c4d5e6f7a8'
down_revision: Union[str, Sequence[str], None] = 'a7c1d2e3f4b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABELAS = [
    'usuarios',
    'setores',
    'arquivos',
    'links',
    'categorias',
    'pastas',
    'items_backlog',
    'reunioes',
    'tarefas_pessoais',
    'mensalidades_clientes',
    'chatbots',
    'chatbot_versoes',
    'chat_mensagens',
    'notebooks',
    'notificacoes',
    'test_suites',
    'test_cenarios',
    'execucoes_avaliacao',
    'resultados_cenario',
]


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    tabelas_existentes = set(inspetor.get_table_names())

    if 'empresas' not in tabelas_existentes:
        op.create_table(
            'empresas',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('nome', sa.String(length=150), nullable=False),
            sa.Column('ativo', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('data_criacao', sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_empresas_id', 'empresas', ['id'], unique=False)

    empresas = sa.table(
        'empresas',
        sa.column('id', sa.Integer),
        sa.column('nome', sa.String),
        sa.column('ativo', sa.Boolean),
        sa.column('data_criacao', sa.DateTime(timezone=True)),
    )
    if not op.get_bind().execute(sa.select(empresas.c.id).limit(1)).first():
        op.bulk_insert(
            empresas,
            [
                {
                    'id': 1,
                    'nome': 'Focus Solutions',
                    'ativo': True,
                    'data_criacao': datetime.now(timezone.utc),
                }
            ],
        )

    for tabela in TABELAS:
        # Bancos legados podem não ter alguma tabela/colluna: aplica só o que falta.
        if tabela not in tabelas_existentes:
            continue
        colunas = {coluna['name'] for coluna in inspetor.get_columns(tabela)}
        if 'empresa_id' in colunas:
            continue
        op.add_column(
            tabela,
            sa.Column('empresa_id', sa.Integer(), nullable=True, server_default='1'),
        )
        op.create_index(f'ix_{tabela}_empresa_id', tabela, ['empresa_id'], unique=False)


def downgrade() -> None:
    for tabela in reversed(TABELAS):
        op.drop_index(f'ix_{tabela}_empresa_id', table_name=tabela)
        op.drop_column(tabela, 'empresa_id')
    op.drop_index('ix_empresas_id', table_name='empresas')
    op.drop_table('empresas')
