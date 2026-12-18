"""adiciona colunas faltantes do banco legado

Revision ID: d8f4a1c6b2e9
Revises: e5b7c9d1f2a4
Create Date: 2026-11-28 15:15:00.000000

Bancos criados antes dos modulos atuais ficaram com quatro tabelas
desatualizadas. Esta revisao adiciona apenas colunas ausentes, preservando
os registros existentes: `setores.status`, `arquivos.categoria_id`,
`arquivos.pasta_id`, `links.categoria` e
`mensalidades_clientes.data_pagamento`.

A revisao e idempotente: em bancos novos, onde a migracao inicial ja criou
essas colunas, ela nao faz nada (antes, o `upgrade head` falhava com
`DuplicateColumn` em instalacoes limpas).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd8f4a1c6b2e9'
down_revision: Union[str, Sequence[str], None] = 'e5b7c9d1f2a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _colunas(tabela: str) -> set[str]:
    """Nomes das colunas existentes na tabela (introspecção do banco atual)."""
    inspetor = sa.inspect(op.get_bind())
    return {coluna['name'] for coluna in inspetor.get_columns(tabela)}


def _fks(tabela: str) -> set[str]:
    """Nomes das foreign keys existentes na tabela."""
    inspetor = sa.inspect(op.get_bind())
    return {fk.get('name') for fk in inspetor.get_foreign_keys(tabela)}


def upgrade() -> None:
    """Adiciona as colunas que os modelos atuais ja esperam, se faltarem."""
    if 'status' not in _colunas('setores'):
        op.add_column(
            'setores',
            sa.Column('status', sa.String(length=50), server_default='ATIVO', nullable=False),
        )
        op.alter_column('setores', 'status', server_default=None)

    colunas_arquivos = _colunas('arquivos')
    fks_arquivos = _fks('arquivos')
    if 'categoria_id' not in colunas_arquivos:
        op.add_column('arquivos', sa.Column('categoria_id', sa.Integer(), nullable=True))
        op.create_foreign_key(
            'fk_arquivos_categoria_id_categorias',
            'arquivos',
            'categorias',
            ['categoria_id'],
            ['id'],
        )
    elif 'fk_arquivos_categoria_id_categorias' not in fks_arquivos:
        op.create_foreign_key(
            'fk_arquivos_categoria_id_categorias',
            'arquivos',
            'categorias',
            ['categoria_id'],
            ['id'],
        )
    if 'pasta_id' not in colunas_arquivos:
        op.add_column('arquivos', sa.Column('pasta_id', sa.Integer(), nullable=True))
        op.create_foreign_key(
            'fk_arquivos_pasta_id_pastas',
            'arquivos',
            'pastas',
            ['pasta_id'],
            ['id'],
        )
    elif 'fk_arquivos_pasta_id_pastas' not in fks_arquivos:
        op.create_foreign_key(
            'fk_arquivos_pasta_id_pastas',
            'arquivos',
            'pastas',
            ['pasta_id'],
            ['id'],
        )

    if 'categoria' not in _colunas('links'):
        op.add_column('links', sa.Column('categoria', sa.String(length=100), nullable=True))

    if 'data_pagamento' not in _colunas('mensalidades_clientes'):
        op.add_column(
            'mensalidades_clientes',
            sa.Column('data_pagamento', sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    """Remove as colunas adicionadas (se existirem), na ordem inversa."""
    if 'data_pagamento' in _colunas('mensalidades_clientes'):
        op.drop_column('mensalidades_clientes', 'data_pagamento')

    if 'categoria' in _colunas('links'):
        op.drop_column('links', 'categoria')

    fks_arquivos = _fks('arquivos')
    if 'fk_arquivos_pasta_id_pastas' in fks_arquivos:
        op.drop_constraint('fk_arquivos_pasta_id_pastas', 'arquivos', type_='foreignkey')
    if 'fk_arquivos_categoria_id_categorias' in fks_arquivos:
        op.drop_constraint(
            'fk_arquivos_categoria_id_categorias', 'arquivos', type_='foreignkey'
        )
    colunas_arquivos = _colunas('arquivos')
    if 'pasta_id' in colunas_arquivos:
        op.drop_column('arquivos', 'pasta_id')
    if 'categoria_id' in colunas_arquivos:
        op.drop_column('arquivos', 'categoria_id')

    if 'status' in _colunas('setores'):
        op.drop_column('setores', 'status')
