"""cria solicitacoes de entrada em empresas

Revision ID: a4b5c6d7e8f9
Revises: f2a3b4c5d6e7
Create Date: 2026-12-18 14:00:00.000000

Tabela dos pedidos de vínculo enviados por usuários recém-cadastrados aos
administradores de uma empresa (fluxo "Tenho um convite").
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a4b5c6d7e8f9'
down_revision: Union[str, Sequence[str], None] = 'f2a3b4c5d6e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    if 'solicitacoes_entrada' in set(inspetor.get_table_names()):
        return

    op.create_table(
        'solicitacoes_entrada',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('empresa_id', sa.Integer(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='PENDENTE'),
        sa.Column('mensagem', sa.String(length=255), nullable=True),
        sa.Column('criado_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('respondido_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('respondido_por_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['empresa_id'], ['empresas.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['respondido_por_id'], ['usuarios.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_solicitacoes_entrada_id', 'solicitacoes_entrada', ['id'], unique=False)
    op.create_index('ix_solicitacoes_entrada_empresa_id', 'solicitacoes_entrada', ['empresa_id'], unique=False)
    op.create_index('ix_solicitacoes_entrada_usuario_id', 'solicitacoes_entrada', ['usuario_id'], unique=False)
    op.create_index('ix_solicitacoes_entrada_status', 'solicitacoes_entrada', ['status'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_solicitacoes_entrada_status', table_name='solicitacoes_entrada')
    op.drop_index('ix_solicitacoes_entrada_usuario_id', table_name='solicitacoes_entrada')
    op.drop_index('ix_solicitacoes_entrada_empresa_id', table_name='solicitacoes_entrada')
    op.drop_index('ix_solicitacoes_entrada_id', table_name='solicitacoes_entrada')
    op.drop_table('solicitacoes_entrada')
