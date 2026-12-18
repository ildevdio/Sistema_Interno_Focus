"""adiciona flag do treinamento de primeiro acesso

Revision ID: f2a3b4c5d6e7
Revises: e8f9a0b1c2d3
Create Date: 2026-12-18 12:00:00.000000

Adiciona ``usuarios.onboarding_concluido``. Usuários já existentes são
marcados como concluídos (não devem ver o treinamento); novos usuários
começam com o treinamento pendente.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f2a3b4c5d6e7'
down_revision: Union[str, Sequence[str], None] = 'e8f9a0b1c2d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    if 'usuarios' not in set(inspetor.get_table_names()):
        return
    colunas = {coluna['name'] for coluna in inspetor.get_columns('usuarios')}
    if 'onboarding_concluido' in colunas:
        return

    op.add_column(
        'usuarios',
        sa.Column(
            'onboarding_concluido',
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    # Usuários existentes já conhecem o sistema: não recebem o treinamento.
    op.execute(
        sa.text('UPDATE usuarios SET onboarding_concluido = :valor').bindparams(
            valor=True
        )
    )


def downgrade() -> None:
    op.drop_column('usuarios', 'onboarding_concluido')
