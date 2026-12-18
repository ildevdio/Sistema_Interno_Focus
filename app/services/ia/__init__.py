"""Pacote do motor de IA dos chatbots.

Reúne os contratos (``base``), os provedores concretos (simulado e
OpenAI-compatível) e a fábrica que escolhe o provedor conforme a
configuração do chatbot.
"""

from app.services.ia.base import (
    ConfiguracaoGeracao,
    MensagemIA,
    ProvedorIA,
    RespostaIA,
)
from app.services.ia.factory import montar_configuracao, obter_provedor

__all__ = [
    "ConfiguracaoGeracao",
    "MensagemIA",
    "ProvedorIA",
    "RespostaIA",
    "montar_configuracao",
    "obter_provedor",
]
