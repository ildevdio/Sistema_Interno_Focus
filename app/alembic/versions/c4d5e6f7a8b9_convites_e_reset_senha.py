"""adiciona convites, reset de senha e flag de troca obrigatoria

Revision ID: c4d5e6f7a8b9
Revises: b3c4d5e6f7a8
Create Date: 2026-03-15 09:00:00.000000

Cria a tabela ``tokens_acesso`` (tokens de uso único para convite e recuperação
de senha, guardados apenas como hash) e a coluna ``usuarios.deve_trocar_senha``.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c4d5e6f7a8b9'
down_revision: Union[str, Sequence[str], None] = 'b3c4d5e6f7a8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    tabelas = set(inspetor.get_table_names())

    if 'tokens_acesso' not in tabelas:
        op.create_table(
            'tokens_acesso',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('usuario_id', sa.Integer(), nullable=False),
            sa.Column('tipo', sa.String(length=20), nullable=False),
            sa.Column('token_hash', sa.String(length=64), nullable=False),
            sa.Column('expira_em', sa.DateTime(timezone=True), nullable=False),
            sa.Column('usado_em', sa.DateTime(timezone=True), nullable=True),
            sa.Column('criado_em', sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_tokens_acesso_id', 'tokens_acesso', ['id'], unique=False)
        op.create_index('ix_tokens_acesso_usuario_id', 'tokens_acesso', ['usuario_id'], unique=False)
        op.create_index('ix_tokens_acesso_tipo', 'tokens_acesso', ['tipo'], unique=False)
        op.create_index('ix_tokens_acesso_token_hash', 'tokens_acesso', ['token_hash'], unique=True)

    if 'usuarios' in tabelas:
        colunas = {coluna['name'] for coluna in inspetor.get_columns('usuarios')}
        if 'deve_trocar_senha' not in colunas:
            op.add_column(
                'usuarios',
                sa.Column(
                    'deve_trocar_senha',
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )


def downgrade() -> None:
    op.drop_column('usuarios', 'deve_trocar_senha')
    op.drop_index('ix_tokens_acesso_token_hash', table_name='tokens_acesso')
    op.drop_index('ix_tokens_acesso_tipo', table_name='tokens_acesso')
    op.drop_index('ix_tokens_acesso_usuario_id', table_name='tokens_acesso')
    op.drop_index('ix_tokens_acesso_id', table_name='tokens_acesso')
    op.drop_table('tokens_acesso')
