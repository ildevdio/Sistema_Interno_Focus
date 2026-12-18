"""cria planos e assinaturas (base comercial com trial)

Revision ID: e7f8a9b0c1d2
Revises: d6e7f8a9b0c1
Create Date: 2026-12-18 10:00:00.000000

Cria o catálogo de planos, a assinatura por empresa e concede:
- plano "Interno Focus" (sem cobrança) à empresa padrão (id 1);
- trial de 14 dias no plano "Pro" às demais empresas existentes.
"""
from datetime import datetime, timedelta, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e7f8a9b0c1d2'
down_revision: Union[str, Sequence[str], None] = 'd6e7f8a9b0c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TRIAL_DIAS = 14

PLANOS = [
    {"id": 1, "nome": "Interno Focus", "descricao": "Uso interno da Focus Solutions.", "preco_mensal": 0, "max_usuarios": 0, "max_storage_mb": 0, "interno": True, "ordem": 0},
    {"id": 2, "nome": "Starter", "descricao": "Para equipes pequenas começarem organizadas.", "preco_mensal": 99, "max_usuarios": 5, "max_storage_mb": 5120, "interno": False, "ordem": 10},
    {"id": 3, "nome": "Pro", "descricao": "Para times em crescimento que centralizam conhecimento.", "preco_mensal": 299, "max_usuarios": 20, "max_storage_mb": 51200, "interno": False, "ordem": 20},
    {"id": 4, "nome": "Business", "descricao": "Para empresas com operação intensa e mais pessoas.", "preco_mensal": 699, "max_usuarios": 50, "max_storage_mb": 204800, "interno": False, "ordem": 30},
    {"id": 5, "nome": "Enterprise", "descricao": "Limites sob medida, SSO e suporte dedicado (sob consulta).", "preco_mensal": 0, "max_usuarios": 0, "max_storage_mb": 0, "interno": False, "ordem": 40},
]


def upgrade() -> None:
    inspetor = sa.inspect(op.get_bind())
    tabelas = set(inspetor.get_table_names())

    if 'planos' not in tabelas:
        op.create_table(
            'planos',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('nome', sa.String(length=80), nullable=False),
            sa.Column('descricao', sa.String(length=255), nullable=True),
            sa.Column('preco_mensal', sa.Numeric(10, 2), nullable=False, server_default='0'),
            sa.Column('max_usuarios', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('max_storage_mb', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('interno', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('ativo', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_planos_id', 'planos', ['id'], unique=False)
        op.create_index('ix_planos_nome', 'planos', ['nome'], unique=True)

    if 'assinaturas' not in tabelas:
        op.create_table(
            'assinaturas',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('empresa_id', sa.Integer(), nullable=False),
            sa.Column('plano_id', sa.Integer(), nullable=False),
            sa.Column('status', sa.String(length=20), nullable=False, server_default='TRIAL'),
            sa.Column('trial_fim', sa.DateTime(timezone=True), nullable=True),
            sa.Column('periodo_fim', sa.DateTime(timezone=True), nullable=True),
            sa.Column('data_inicio', sa.DateTime(timezone=True), nullable=True),
            sa.Column('atualizado_em', sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(['empresa_id'], ['empresas.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['plano_id'], ['planos.id']),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index('ix_assinaturas_id', 'assinaturas', ['id'], unique=False)
        op.create_index('ix_assinaturas_empresa_id', 'assinaturas', ['empresa_id'], unique=True)
        op.create_index('ix_assinaturas_plano_id', 'assinaturas', ['plano_id'], unique=False)
        op.create_index('ix_assinaturas_status', 'assinaturas', ['status'], unique=False)

    conexao = op.get_bind()

    # Catálogo inicial de planos (apenas quando vazio).
    if not conexao.execute(sa.text('SELECT id FROM planos LIMIT 1')).first():
        planos_t = sa.table(
            'planos',
            sa.column('id', sa.Integer),
            sa.column('nome', sa.String),
            sa.column('descricao', sa.String),
            sa.column('preco_mensal', sa.Numeric),
            sa.column('max_usuarios', sa.Integer),
            sa.column('max_storage_mb', sa.Integer),
            sa.column('interno', sa.Boolean),
            sa.column('ordem', sa.Integer),
        )
        op.bulk_insert(planos_t, PLANOS)

    # Assinatura para cada empresa já existente.
    if 'empresas' in tabelas and not conexao.execute(
        sa.text('SELECT id FROM assinaturas LIMIT 1')
    ).first():
        agora = datetime.now(timezone.utc)
        assinaturas_t = sa.table(
            'assinaturas',
            sa.column('empresa_id', sa.Integer),
            sa.column('plano_id', sa.Integer),
            sa.column('status', sa.String),
            sa.column('trial_fim', sa.DateTime(timezone=True)),
            sa.column('periodo_fim', sa.DateTime(timezone=True)),
            sa.column('data_inicio', sa.DateTime(timezone=True)),
            sa.column('atualizado_em', sa.DateTime(timezone=True)),
        )
        linhas = []
        for (empresa_id,) in conexao.execute(sa.text('SELECT id FROM empresas ORDER BY id')):
            if empresa_id == 1:
                linhas.append(
                    {
                        'empresa_id': empresa_id,
                        'plano_id': 1,
                        'status': 'ATIVA',
                        'trial_fim': None,
                        'periodo_fim': None,
                        'data_inicio': agora,
                        'atualizado_em': agora,
                    }
                )
            else:
                linhas.append(
                    {
                        'empresa_id': empresa_id,
                        'plano_id': 3,
                        'status': 'TRIAL',
                        'trial_fim': agora + timedelta(days=TRIAL_DIAS),
                        'periodo_fim': None,
                        'data_inicio': agora,
                        'atualizado_em': agora,
                    }
                )
        if linhas:
            op.bulk_insert(assinaturas_t, linhas)


def downgrade() -> None:
    op.drop_index('ix_assinaturas_status', table_name='assinaturas')
    op.drop_index('ix_assinaturas_plano_id', table_name='assinaturas')
    op.drop_index('ix_assinaturas_empresa_id', table_name='assinaturas')
    op.drop_index('ix_assinaturas_id', table_name='assinaturas')
    op.drop_table('assinaturas')
    op.drop_index('ix_planos_nome', table_name='planos')
    op.drop_index('ix_planos_id', table_name='planos')
    op.drop_table('planos')
