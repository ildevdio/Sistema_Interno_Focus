"""Modelos do backlog e de sua configuração.

Além dos itens de trabalho, guarda a configuração por empresa usada pela
interface de Sessões: tipos, etapas (colunas do kanban), campos extras e as
sessões kanban nomeadas que viram abas.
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
)
from sqlalchemy.orm import relationship

from app.core.tenant import EmpresaTenantMixin
from app.database import Base


class ItemBacklog(EmpresaTenantMixin, Base):
    """Item do backlog com tipo, prioridade, status e vínculos de autor e setor."""

    __tablename__ = "items_backlog"

    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(150), nullable=False)
    descricao = Column(String(500), nullable=True)
    tipo = Column(String(50), nullable=False)
    prioridade = Column(String(50), default="MEDIA", nullable=False)
    status = Column(String(50), default="PENDENTE", nullable=False)
    # Sessão kanban à qual o item pertence (None = aba "Geral").
    sessao_id = Column(
        Integer, ForeignKey("backlog_sessoes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Valores dos campos extras configuráveis: {"<campo_id>": valor}.
    campos_extras = Column(JSON, nullable=True)
    data_criacao = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Setor é opcional, permitindo itens sem setor específico.
    autor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    setor_id = Column(Integer, ForeignKey("setores.id"), nullable=True)

    autor = relationship("Usuario", back_populates="items_backlog")
    setor = relationship("Setor", back_populates="items_backlog")
    sessao = relationship("BacklogSessao", back_populates="itens")


class BacklogTipo(EmpresaTenantMixin, Base):
    """Tipo de item configurável (ex.: FEATURE, BUG) por empresa."""

    __tablename__ = "backlog_tipos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(60), nullable=False)
    cor = Column(String(20), nullable=True)
    ordem = Column(Integer, default=0, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class BacklogEtapa(EmpresaTenantMixin, Base):
    """Etapa do kanban (coluna) configurável por empresa."""

    __tablename__ = "backlog_etapas"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(60), nullable=False)
    cor = Column(String(20), nullable=True)
    ordem = Column(Integer, default=0, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class BacklogCampo(EmpresaTenantMixin, Base):
    """Campo extra configurável do formulário de item do backlog."""

    __tablename__ = "backlog_campos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(60), nullable=False)
    # TEXTO, NUMERO, DATA, SELECAO ou CHECKBOX.
    tipo_campo = Column(String(20), default="TEXTO", nullable=False)
    # Opções da lista quando tipo_campo == "SELECAO".
    opcoes = Column(JSON, nullable=True)
    obrigatorio = Column(Boolean, default=False, nullable=False)
    ordem = Column(Integer, default=0, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class BacklogSessao(EmpresaTenantMixin, Base):
    """Sessão kanban nomeada; cada sessão vira uma aba da categoria Sessões."""

    __tablename__ = "backlog_sessoes"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(80), nullable=False)
    descricao = Column(String(255), nullable=True)
    ordem = Column(Integer, default=0, nullable=False)
    ativa = Column(Boolean, default=True, nullable=False)
    data_criacao = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    criador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    criador = relationship("Usuario")
    itens = relationship("ItemBacklog", back_populates="sessao")

    @property
    def total_itens(self) -> int:
        """Quantidade de itens vinculados à sessão (exposta no schema de resposta)."""
        return len(self.itens)
