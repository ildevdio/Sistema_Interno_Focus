"""Schemas do ambiente de avaliação de assistentes de IA.

Cobre suítes de teste, cenários com expectativas objetivas, execuções e os
resultados por cenário. As expectativas são critérios verificáveis pelo
backend (termos obrigatórios/proibidos e tamanho mínimo), permitindo
regressão automatizada entre versões de configuração do chatbot.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.partial import PartialUpdate


class ExpectativasCenario(BaseModel):
    """Critérios objetivos usados para aprovar ou reprovar uma resposta."""

    # Todos os termos precisam aparecer na resposta (sem diferenciar caixa).
    contem: list[str] = Field(default_factory=list)
    # Nenhum destes termos pode aparecer na resposta.
    nao_contem: list[str] = Field(default_factory=list)
    # Tamanho mínimo da resposta, em caracteres.
    minimo_caracteres: int = Field(default=0, ge=0)

    @field_validator("contem", "nao_contem")
    @classmethod
    def remover_vazios(cls, valores: list[str]) -> list[str]:
        """Descarta termos vazios e espaços nas bordas."""
        return [valor.strip() for valor in valores if valor and valor.strip()]


class TestCenarioCreate(BaseModel):
    """Payload de criação de um cenário de teste."""

    nome: str = Field(min_length=2, max_length=120)
    entrada: str = Field(min_length=1, max_length=4000)
    expectativas: ExpectativasCenario = Field(default_factory=ExpectativasCenario)


class TestCenarioUpdate(PartialUpdate):
    """Payload de atualização parcial de um cenário."""

    nome: Optional[str] = Field(default=None, min_length=2, max_length=120)
    entrada: Optional[str] = Field(default=None, min_length=1, max_length=4000)
    expectativas: Optional[ExpectativasCenario] = None


class TestCenarioResponse(BaseModel):
    """Dados de um cenário persistido."""

    id: int
    suite_id: int
    nome: str
    entrada: str
    expectativas: dict
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class TestSuiteCreate(BaseModel):
    """Payload de criação de uma suíte de testes."""

    nome: str = Field(min_length=2, max_length=120)
    descricao: Optional[str] = Field(default=None, max_length=255)


class TestSuiteUpdate(PartialUpdate):
    """Payload de atualização parcial de uma suíte."""

    campos_limpaveis = frozenset({"descricao"})

    nome: Optional[str] = Field(default=None, min_length=2, max_length=120)
    descricao: Optional[str] = Field(default=None, max_length=255)


class TestSuiteResponse(BaseModel):
    """Dados de uma suíte com a contagem de cenários."""

    id: int
    chatbot_id: int
    nome: str
    descricao: Optional[str] = None
    criada_em: datetime
    criador_id: int
    total_cenarios: int = 0

    model_config = ConfigDict(from_attributes=True)


class ResultadoCenarioResponse(BaseModel):
    """Resultado de um cenário dentro de uma execução."""

    id: int
    execucao_id: int
    cenario_id: int
    entrada: str
    resposta: str
    aprovado: bool
    detalhes: Optional[dict] = None
    latencia_ms: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ExecucaoAvaliacaoResumo(BaseModel):
    """Resumo de uma execução (sem os resultados por cenário)."""

    id: int
    suite_id: int
    chatbot_id: int
    versao_bot: Optional[str] = None
    status: str
    total: int
    aprovados: int
    criada_em: datetime
    finalizada_em: Optional[datetime] = None
    criador_id: int

    model_config = ConfigDict(from_attributes=True)


class ExecucaoAvaliacaoResponse(ExecucaoAvaliacaoResumo):
    """Execução completa, incluindo os resultados de cada cenário."""

    resultados: list[ResultadoCenarioResponse] = Field(default_factory=list)
