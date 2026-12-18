"""Fábrica de provedores e configuração de geração dos chatbots.

Escolhe o provedor a partir da configuração do chatbot e do ambiente,
centralizando as regras (ex.: exigir chave para o provedor real).
"""

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.model.chatbot import Chatbot
from app.services.ia.base import ConfiguracaoGeracao, ProvedorIA
from app.services.ia.openai_compativel import ProvedorOpenAICompativel
from app.services.ia.simulado import ProvedorSimulado

# Provedores aceitos na configuração de um chatbot.
PROVEDORES_VALIDOS = frozenset({"simulado", "openai_compativel"})


def obter_provedor(chatbot: Chatbot) -> ProvedorIA:
    """Instancia o provedor configurado para o chatbot.

    Args:
        chatbot: Chatbot cuja configuração de provedor será usada.

    Returns:
        ``ProvedorOpenAICompativel`` quando configurado e com chave presente,
        ou ``ProvedorSimulado`` nos demais casos.

    Raises:
        HTTPException: 503 quando o provedor real foi escolhido mas a chave
            ``IA_API_KEY`` não está configurada no ambiente.
    """
    settings = get_settings()
    escolhido = (chatbot.provedor or settings.ia_provedor_padrao or "simulado").strip().lower()

    if escolhido == "openai_compativel":
        if not settings.ia_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Provedor de IA real não configurado: defina IA_API_KEY "
                    "no ambiente para usar openai_compativel"
                ),
            )
        return ProvedorOpenAICompativel(
            base_url=settings.ia_base_url,
            api_key=settings.ia_api_key,
            timeout_segundos=settings.ia_timeout_segundos,
        )

    return ProvedorSimulado()


def montar_configuracao(chatbot: Chatbot) -> ConfiguracaoGeracao:
    """Monta os parâmetros de geração a partir do chatbot e dos padrões do ambiente."""
    settings = get_settings()
    return ConfiguracaoGeracao(
        modelo=chatbot.modelo or "gpt-4o",
        temperatura=chatbot.temperatura if chatbot.temperatura is not None else 0.7,
        top_p=chatbot.top_p if chatbot.top_p is not None else 1.0,
        max_tokens=chatbot.max_tokens or settings.ia_max_tokens_padrao,
    )
