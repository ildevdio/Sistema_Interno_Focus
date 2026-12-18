"""Modelos do ambiente de avaliação de assistentes de IA.

Uma suíte agrupa cenários de teste com expectativas objetivas; cada execução
registra a resposta do chatbot para cada cenário e se ele foi aprovado,
formando um histórico comparável entre versões de configuração.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.tenant import EmpresaTenantMixin
from app.database import Base


class TestSuite(EmpresaTenantMixin, Base):
    """Conjunto nomeado de cenários de teste de um chatbot."""

    __tablename__ = "test_suites"

    id = Column(Integer, primary_key=True, index=True)
    chatbot_id = Column(
        Integer, ForeignKey("chatbots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nome = Column(String(120), nullable=False)
    descricao = Column(String(255), nullable=True)
    criada_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    criador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    chatbot = relationship("Chatbot", back_populates="test_suites")
    criador = relationship("Usuario")
    cenarios = relationship(
        "TestCenario", back_populates="suite", cascade="all, delete-orphan"
    )
    execucoes = relationship(
        "ExecucaoAvaliacao", back_populates="suite", cascade="all, delete-orphan"
    )

    @property
    def total_cenarios(self) -> int:
        """Quantidade de cenários da suíte (exposta nos schemas de resposta)."""
        return len(self.cenarios)


class TestCenario(EmpresaTenantMixin, Base):
    """Entrada de teste com expectativas objetivas sobre a resposta."""

    __tablename__ = "test_cenarios"

    id = Column(Integer, primary_key=True, index=True)
    suite_id = Column(
        Integer, ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nome = Column(String(120), nullable=False)
    # Mensagem enviada ao chatbot durante a execução.
    entrada = Column(Text, nullable=False)
    # Critérios de aprovação: contém, não contém, tamanho mínimo etc.
    expectativas = Column(JSON, nullable=False, default=dict)
    criado_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    suite = relationship("TestSuite", back_populates="cenarios")
    resultados = relationship(
        "ResultadoCenario", back_populates="cenario", cascade="all, delete-orphan"
    )


class ExecucaoAvaliacao(EmpresaTenantMixin, Base):
    """Execução completa de uma suíte contra a configuração atual do chatbot."""

    __tablename__ = "execucoes_avaliacao"

    id = Column(Integer, primary_key=True, index=True)
    suite_id = Column(
        Integer, ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chatbot_id = Column(
        Integer, ForeignKey("chatbots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Versão textual do bot no momento da execução (para comparação futura).
    versao_bot = Column(String(30), nullable=True)
    # EXECUTANDO, CONCLUIDA ou FALHOU.
    status = Column(String(20), default="EXECUTANDO", server_default="EXECUTANDO", nullable=False)
    total = Column(Integer, default=0, nullable=False)
    aprovados = Column(Integer, default=0, nullable=False)
    criada_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    finalizada_em = Column(DateTime(timezone=True), nullable=True)
    criador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    suite = relationship("TestSuite", back_populates="execucoes")
    chatbot = relationship("Chatbot")
    criador = relationship("Usuario")
    resultados = relationship(
        "ResultadoCenario", back_populates="execucao", cascade="all, delete-orphan"
    )


class ResultadoCenario(EmpresaTenantMixin, Base):
    """Resposta obtida para um cenário e o veredito da avaliação."""

    __tablename__ = "resultados_cenario"

    id = Column(Integer, primary_key=True, index=True)
    execucao_id = Column(
        Integer,
        ForeignKey("execucoes_avaliacao.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cenario_id = Column(
        Integer, ForeignKey("test_cenarios.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Cópias da entrada/resposta preservam o histórico mesmo se o cenário mudar.
    entrada = Column(Text, nullable=False)
    resposta = Column(Text, nullable=False, default="")
    aprovado = Column(Boolean, default=False, nullable=False)
    # Detalhes da verificação: falhas por expectativa, erro do provedor etc.
    detalhes = Column(JSON, nullable=True)
    latencia_ms = Column(Integer, nullable=True)

    execucao = relationship("ExecucaoAvaliacao", back_populates="resultados")
    cenario = relationship("TestCenario", back_populates="resultados")
