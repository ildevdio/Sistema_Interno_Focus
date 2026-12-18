"""Modelos de chatbots, versões de configuração e mensagens.

Representa os chatbots configurados, seu criador, os snapshots versionados
de configuração e o histórico de mensagens trocadas em cada conversa,
separando conversas de produção das sessões efêmeras do playground.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.tenant import EmpresaTenantMixin
from app.database import Base


class Chatbot(EmpresaTenantMixin, Base):
    """Configuração de um chatbot, incluindo versão, status, modelo e parâmetros."""

    __tablename__ = "chatbots"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    descricao = Column(String(255), nullable=True)
    versao = Column(String(30), default="v1.0", nullable=False)
    status = Column(String(30), default="OFFLINE", nullable=False)
    modelo = Column(String(80), default="gpt-4o", nullable=False)

    # ---- Configuração de comportamento do assistente ----
    # Provedor de IA usado: "simulado" (regras locais) ou "openai_compativel".
    provedor = Column(String(30), default="simulado", server_default="simulado", nullable=False)
    # Persona/doutrina do assistente enviada como mensagem de sistema.
    system_prompt = Column(Text, nullable=True)
    # Parâmetros de geração reproduzíveis por versão de configuração.
    temperatura = Column(Float, default=0.7, server_default="0.7", nullable=False)
    top_p = Column(Float, default=1.0, server_default="1.0", nullable=False)
    max_tokens = Column(Integer, default=512, server_default="512", nullable=False)

    data_criacao = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    criador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    criador = relationship("Usuario", back_populates="chatbots_criados")
    # Ao excluir o chatbot, suas mensagens também são removidas.
    mensagens = relationship("ChatMensagem", back_populates="chatbot", cascade="all, delete-orphan")
    # Snapshots de configuração (versões) do chatbot.
    versoes = relationship(
        "ChatbotVersao", back_populates="chatbot", cascade="all, delete-orphan"
    )
    # Suítes de avaliação vinculadas ao chatbot.
    test_suites = relationship(
        "TestSuite", back_populates="chatbot", cascade="all, delete-orphan"
    )


class ChatbotVersao(EmpresaTenantMixin, Base):
    """Snapshot imutável da configuração de um chatbot em um momento.

    Cada versão guarda um dicionário com os campos configuráveis do bot,
    permitindo comparar, restaurar e publicar configurações de forma
    controlada (o equivalente a um "checkpoint" de doutrina).
    """

    __tablename__ = "chatbot_versoes"

    id = Column(Integer, primary_key=True, index=True)
    chatbot_id = Column(
        Integer, ForeignKey("chatbots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Número sequencial da versão dentro do chatbot (1, 2, 3...).
    numero = Column(Integer, nullable=False)
    # Configuração completa serializada (nome, prompt, parâmetros etc.).
    config = Column(JSON, nullable=False)
    # Indica a versão marcada como publicada/vigente.
    publicada = Column(Boolean, default=False, nullable=False)
    criada_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    criada_por_id = Column(
        Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True
    )

    chatbot = relationship("Chatbot", back_populates="versoes")
    criada_por = relationship("Usuario")


class ChatMensagem(EmpresaTenantMixin, Base):
    """Mensagem de uma conversa, indicando papel, canal e avaliação humana."""

    __tablename__ = "chat_mensagens"

    id = Column(Integer, primary_key=True, index=True)
    chatbot_id = Column(Integer, ForeignKey("chatbots.id", ondelete="CASCADE"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    # Papel da mensagem na conversa, como USER ou ASSISTANT.
    papel = Column(String(20), nullable=False)
    conteudo = Column(Text, nullable=False)
    # Canal da conversa: PRODUCAO (histórico real) ou PLAYGROUND (teste efêmero).
    canal = Column(
        String(20), default="PRODUCAO", server_default="PRODUCAO", nullable=False, index=True
    )
    # Avaliação humana da resposta: -1 (ruim), 0 (neutra), 1 (boa) ou NULL.
    avaliacao = Column(Integer, nullable=True)
    # Métricas da geração (preenchidas apenas na resposta do assistente).
    latencia_ms = Column(Integer, nullable=True)
    tokens_usados = Column(Integer, nullable=True)
    criado_em = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    chatbot = relationship("Chatbot", back_populates="mensagens")
    usuario = relationship("Usuario", back_populates="mensagens_chat")
