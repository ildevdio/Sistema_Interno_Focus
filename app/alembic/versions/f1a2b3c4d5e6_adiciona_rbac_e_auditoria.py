"""adiciona rbac por modulo e auditoria

Revision ID: f1a2b3c4d5e6
Revises: e5b7c9d1f2a4
Create Date: 2026-03-13 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, Sequence[str], None] = 'e5b7c9d1f2a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('usuarios', sa.Column('tipo_acesso', sa.String(length=20), server_default='FOCUS', nullable=False))
    op.add_column('usuarios', sa.Column('modulos_permitidos', sa.JSON(), nullable=True))

    op.create_table(
        'auditorias',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('usuario_id', sa.Integer(), nullable=True),
        sa.Column('acao', sa.String(length=80), nullable=False),
        sa.Column('entidade', sa.String(length=80), nullable=False),
        sa.Column('entidade_id', sa.Integer(), nullable=True),
        sa.Column('detalhes', sa.Text(), nullable=True),
        sa.Column('ip', sa.String(length=64), nullable=True),
        sa.Column('criado_em', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_auditorias_id'), 'auditorias', ['id'], unique=False)
    op.create_index(op.f('ix_auditorias_usuario_id'), 'auditorias', ['usuario_id'], unique=False)
    op.create_index(op.f('ix_auditorias_acao'), 'auditorias', ['acao'], unique=False)
    op.create_index(op.f('ix_auditorias_entidade'), 'auditorias', ['entidade'], unique=False)
    op.create_index(op.f('ix_auditorias_criado_em'), 'auditorias', ['criado_em'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_auditorias_criado_em'), table_name='auditorias')
    op.drop_index(op.f('ix_auditorias_entidade'), table_name='auditorias')
    op.drop_index(op.f('ix_auditorias_acao'), table_name='auditorias')
    op.drop_index(op.f('ix_auditorias_usuario_id'), table_name='auditorias')
    op.drop_index(op.f('ix_auditorias_id'), table_name='auditorias')
    op.drop_table('auditorias')
    op.drop_column('usuarios', 'modulos_permitidos')
    op.drop_column('usuarios', 'tipo_acesso')
