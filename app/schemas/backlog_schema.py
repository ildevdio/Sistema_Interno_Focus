"""Schemas Pydantic do backlog de demandas internas.

O tipo e a etapa (status) deixaram de ser enums fixos: cada empresa pode
configurar seus próprios valores (ver ``backlog_config_schema``). Os valores
históricos continuam sendo os padrões e são usados como fallback quando não
há configuração cadastrada.
"""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.partial import PartialUpdate

# Valores históricos, usados como padrão/fallback quando a empresa ainda não
# configurou tipos e etapas próprios.
TIPOS_BACKLOG_PADRAO: tuple[str, ...] = ("FEATURE", "BUG", "MELHORIA", "INFRA", "OUTRO")
ETAPAS_BACKLOG_PADRAO: tuple[str, ...] = ("PENDENTE", "EM_ANDAMENTO", "CONCLUIDO")
# Prioridades continuam fixas (não são configuráveis nesta versão).
PrioridadeBacklog = Literal["BAIXA", "MEDIA", "ALTA"]


class BacklogCreate(BaseModel):
    """Payload de entrada para criação de um item de backlog."""

    # Título do item, entre 3 e 150 caracteres.
    titulo: str = Field(min_length=3, max_length=150)
    # Descrição detalhada opcional, até 500 caracteres.
    descricao: Optional[str] = Field(default=None, max_length=500)
    # Tipo obrigatório; validado contra a configuração da empresa no serviço.
    tipo: str = Field(min_length=2, max_length=50)
    # Prioridade com padrão "MEDIA" quando não informada.
    prioridade: PrioridadeBacklog = "MEDIA"
    # Etapa (status) inicial; validada contra as etapas configuradas.
    status: str = Field(default="PENDENTE", min_length=2, max_length=50)
    # Setor responsável (chave estrangeira); opcional.
    setor_id: Optional[int] = None
    # Sessão kanban (aba) à qual o item pertence; None = aba "Geral".
    sessao_id: Optional[int] = None
    # Valores dos campos extras configuráveis: {"<campo_id>": valor}.
    campos_extras: Optional[dict[str, Any]] = None


class BacklogResponse(BaseModel):
    """Modelo de saída com os dados de um item de backlog."""

    id: int
    titulo: str
    descricao: Optional[str] = None
    # Tipo/etapa/prioridade são expostos como texto simples.
    tipo: str
    prioridade: str
    status: str
    sessao_id: Optional[int] = None
    campos_extras: Optional[dict[str, Any]] = None
    # Data/hora de criação do registro.
    data_criacao: datetime
    setor_id: Optional[int] = None
    # Usuário que criou o item (obrigatório na resposta).
    autor_id: int

    model_config = ConfigDict(from_attributes=True)


class BacklogUpdate(PartialUpdate):
    """Payload de atualização parcial de um item de backlog.

    Todos os campos são opcionais; a exigência de ao menos um campo é
    herdada de ``PartialUpdate``.
    """

    # ``descricao``, ``setor_id``, ``sessao_id`` e ``campos_extras`` são
    # nullable no banco. Os demais só são opcionais no PATCH.
    campos_limpaveis = frozenset({"descricao", "setor_id", "sessao_id", "campos_extras"})

    titulo: Optional[str] = Field(default=None, min_length=3, max_length=150)
    descricao: Optional[str] = Field(default=None, max_length=500)
    tipo: Optional[str] = Field(default=None, min_length=2, max_length=50)
    prioridade: Optional[PrioridadeBacklog] = None
    status: Optional[str] = Field(default=None, min_length=2, max_length=50)
    setor_id: Optional[int] = None
    sessao_id: Optional[int] = None
    campos_extras: Optional[dict[str, Any]] = None


class BacklogStatusUpdate(BaseModel):
    """Payload dedicado a alterar somente a etapa (status) de um item."""

    # Novo status, validado contra as etapas configuradas da empresa.
    status: str = Field(min_length=2, max_length=50)
