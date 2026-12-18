"""Contratos do motor de IA usado pelos assistentes.

Define as estruturas trocadas entre o serviço de chatbots e os provedores
concretos (simulado ou OpenAI-compatível), mantendo o restante do sistema
independente de um fornecedor específico.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

# Papéis aceitos no formato de mensagens estilo OpenAI.
PapelIA = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class MensagemIA:
    """Uma mensagem enviada ao modelo, com papel e conteúdo."""

    papel: PapelIA
    conteudo: str


@dataclass(frozen=True)
class ConfiguracaoGeracao:
    """Parâmetros de geração aplicados a uma chamada do modelo."""

    modelo: str
    temperatura: float = 0.7
    top_p: float = 1.0
    max_tokens: int = 512


@dataclass
class RespostaIA:
    """Resposta gerada pelo modelo, com métricas opcionais de uso."""

    conteudo: str
    tokens_usados: int | None = None
    latencia_ms: int | None = None


class ProvedorIA(ABC):
    """Interface comum a todos os provedores de IA dos chatbots."""

    # Identificador curto persistido na configuração do chatbot.
    nome: str = "base"

    @abstractmethod
    def gerar(
        self,
        mensagens: list[MensagemIA],
        config: ConfiguracaoGeracao,
    ) -> RespostaIA:
        """Gera uma resposta para a conversa informada.

        Args:
            mensagens: Histórico montado (system prompt + contexto + mensagem atual).
            config: Parâmetros de geração (modelo, temperatura, limites).

        Returns:
            A resposta gerada com métricas de latência/tokens quando disponíveis.

        Raises:
            HTTPException: quando o provedor não está disponível ou falha.
        """
