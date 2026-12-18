"""configuracao de IA, playground, versoes e ambiente de avaliacao

Revision ID: a7c1d2e3f4b5
Revises: d8f4a1c6b2e9, f1a2b3c4d5e6
Create Date: 2026-12-17 10:00:00.000000

Revisão de merge: o grafo tinha dois heads (colunas legadas e RBAC/auditoria).
Esta revisão une os dois e adiciona a camada de IA dos assistentes:
configuração versionada do chatbot, separação de canais (produção/playground),
métricas das respostas e as tabelas do ambiente de avaliação.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7c1d2e3f4b5'
down_revision: Union[str, Sequence[str], None] = ('d8f4a1c6b2e9', 'f1a2b3c4d5e6')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- Configuração de comportamento do chatbot ----
    op.add_column(
        'chatbots',
        sa.Column('provedor', sa.String(length=30), server_default='simulado', nullable=False),
    )
    op.add_column('chatbots', sa.Column('system_prompt', sa.Text(), nullable=True))
    op.add_column(
        'chatbots',
        sa.Column('temperatura', sa.Float(), server_default='0.7', nullable=False),
    )
    op.add_column(
        'chatbots', sa.Column('top_p', sa.Float(), server_default='1.0', nullable=False)
    )
    op.add_column(
        'chatbots', sa.Column('max_tokens', sa.Integer(), server_default='512', nullable=False)
    )

    # ---- Canal, avaliação humana e métricas das mensagens ----
    op.add_column(
        'chat_mensagens',
        sa.Column('canal', sa.String(length=20), server_default='PRODUCAO', nullable=False),
    )
    op.add_column('chat_mensagens', sa.Column('avaliacao', sa.Integer(), nullable=True))
    op.add_column('chat_mensagens', sa.Column('latencia_ms', sa.Integer(), nullable=True))
    op.add_column('chat_mensagens', sa.Column('tokens_usados', sa.Integer(), nullable=True))
    op.create_index(op.f('ix_chat_mensagens_canal'), 'chat_mensagens', ['canal'], unique=False)

    # ---- Auditoria: vínculo opcional com o chatbot do evento ----
    op.add_column('auditorias', sa.Column('chatbot_id', sa.Integer(), nullable=True))
    op.create_foreign_key(
        'fk_auditorias_chatbot_id',
        'auditorias',
        'chatbots',
        ['chatbot_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(op.f('ix_auditorias_chatbot_id'), 'auditorias', ['chatbot_id'], unique=False)

    # ---- Snapshots de configuração ----
    op.create_table(
        'chatbot_versoes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('chatbot_id', sa.Integer(), nullable=False),
        sa.Column('numero', sa.Integer(), nullable=False),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('publicada', sa.Boolean(), nullable=False),
        sa.Column('criada_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('criada_por_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['chatbot_id'], ['chatbots.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['criada_por_id'], ['usuarios.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_chatbot_versoes_id'), 'chatbot_versoes', ['id'], unique=False)
    op.create_index(
        op.f('ix_chatbot_versoes_chatbot_id'), 'chatbot_versoes', ['chatbot_id'], unique=False
    )

    # ---- Suítes de teste ----
    op.create_table(
        'test_suites',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('chatbot_id', sa.Integer(), nullable=False),
        sa.Column('nome', sa.String(length=120), nullable=False),
        sa.Column('descricao', sa.String(length=255), nullable=True),
        sa.Column('criada_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('criador_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['chatbot_id'], ['chatbots.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['criador_id'], ['usuarios.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_test_suites_id'), 'test_suites', ['id'], unique=False)
    op.create_index(
        op.f('ix_test_suites_chatbot_id'), 'test_suites', ['chatbot_id'], unique=False
    )

    # ---- Cenários de teste ----
    op.create_table(
        'test_cenarios',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('suite_id', sa.Integer(), nullable=False),
        sa.Column('nome', sa.String(length=120), nullable=False),
        sa.Column('entrada', sa.Text(), nullable=False),
        sa.Column('expectativas', sa.JSON(), nullable=False),
        sa.Column('criado_em', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['suite_id'], ['test_suites.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_test_cenarios_id'), 'test_cenarios', ['id'], unique=False)
    op.create_index(
        op.f('ix_test_cenarios_suite_id'), 'test_cenarios', ['suite_id'], unique=False
    )

    # ---- Execuções de avaliação ----
    op.create_table(
        'execucoes_avaliacao',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('suite_id', sa.Integer(), nullable=False),
        sa.Column('chatbot_id', sa.Integer(), nullable=False),
        sa.Column('versao_bot', sa.String(length=30), nullable=True),
        sa.Column('status', sa.String(length=20), server_default='EXECUTANDO', nullable=False),
        sa.Column('total', sa.Integer(), nullable=False),
        sa.Column('aprovados', sa.Integer(), nullable=False),
        sa.Column('criada_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finalizada_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('criador_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['suite_id'], ['test_suites.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['chatbot_id'], ['chatbots.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['criador_id'], ['usuarios.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_execucoes_avaliacao_id'), 'execucoes_avaliacao', ['id'], unique=False
    )
    op.create_index(
        op.f('ix_execucoes_avaliacao_suite_id'),
        'execucoes_avaliacao',
        ['suite_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_execucoes_avaliacao_chatbot_id'),
        'execucoes_avaliacao',
        ['chatbot_id'],
        unique=False,
    )

    # ---- Resultados por cenário ----
    op.create_table(
        'resultados_cenario',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('execucao_id', sa.Integer(), nullable=False),
        sa.Column('cenario_id', sa.Integer(), nullable=False),
        sa.Column('entrada', sa.Text(), nullable=False),
        sa.Column('resposta', sa.Text(), nullable=False),
        sa.Column('aprovado', sa.Boolean(), nullable=False),
        sa.Column('detalhes', sa.JSON(), nullable=True),
        sa.Column('latencia_ms', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['execucao_id'], ['execucoes_avaliacao.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['cenario_id'], ['test_cenarios.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_resultados_cenario_id'), 'resultados_cenario', ['id'], unique=False)
    op.create_index(
        op.f('ix_resultados_cenario_execucao_id'),
        'resultados_cenario',
        ['execucao_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_resultados_cenario_cenario_id'),
        'resultados_cenario',
        ['cenario_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_resultados_cenario_cenario_id'), table_name='resultados_cenario')
    op.drop_index(op.f('ix_resultados_cenario_execucao_id'), table_name='resultados_cenario')
    op.drop_index(op.f('ix_resultados_cenario_id'), table_name='resultados_cenario')
    op.drop_table('resultados_cenario')

    op.drop_index(op.f('ix_execucoes_avaliacao_chatbot_id'), table_name='execucoes_avaliacao')
    op.drop_index(op.f('ix_execucoes_avaliacao_suite_id'), table_name='execucoes_avaliacao')
    op.drop_index(op.f('ix_execucoes_avaliacao_id'), table_name='execucoes_avaliacao')
    op.drop_table('execucoes_avaliacao')

    op.drop_index(op.f('ix_test_cenarios_suite_id'), table_name='test_cenarios')
    op.drop_index(op.f('ix_test_cenarios_id'), table_name='test_cenarios')
    op.drop_table('test_cenarios')

    op.drop_index(op.f('ix_test_suites_chatbot_id'), table_name='test_suites')
    op.drop_index(op.f('ix_test_suites_id'), table_name='test_suites')
    op.drop_table('test_suites')

    op.drop_index(op.f('ix_chatbot_versoes_chatbot_id'), table_name='chatbot_versoes')
    op.drop_index(op.f('ix_chatbot_versoes_id'), table_name='chatbot_versoes')
    op.drop_table('chatbot_versoes')

    op.drop_index(op.f('ix_auditorias_chatbot_id'), table_name='auditorias')
    op.drop_constraint('fk_auditorias_chatbot_id', 'auditorias', type_='foreignkey')
    op.drop_column('auditorias', 'chatbot_id')

    op.drop_index(op.f('ix_chat_mensagens_canal'), table_name='chat_mensagens')
    op.drop_column('chat_mensagens', 'tokens_usados')
    op.drop_column('chat_mensagens', 'latencia_ms')
    op.drop_column('chat_mensagens', 'avaliacao')
    op.drop_column('chat_mensagens', 'canal')

    op.drop_column('chatbots', 'max_tokens')
    op.drop_column('chatbots', 'top_p')
    op.drop_column('chatbots', 'temperatura')
    op.drop_column('chatbots', 'system_prompt')
    op.drop_column('chatbots', 'provedor')
