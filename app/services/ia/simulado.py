"""Provedor simulado de IA.

Mantém o comportamento histórico do sistema (respostas por palavras-chave),
servindo como padrão de desenvolvimento e como fallback quando nenhum
provedor real está configurado. Não faz chamadas de rede.
"""

import time

from app.services.ia.base import (
    ConfiguracaoGeracao,
    MensagemIA,
    ProvedorIA,
    RespostaIA,
)


def gerar_resposta_simulada(conteudo: str) -> str:
    """Gera uma resposta simulada com base em palavras-chave da mensagem.

    Não há integração com modelo de linguagem real: é um mecanismo de regras
    simples usado para simular o atendimento do chatbot.

    Args:
        conteudo: Texto enviado pelo usuário.

    Returns:
        A string de resposta correspondente à primeira regra que casar ou uma
        resposta genérica padrão.

    Raises:
        Nenhuma exceção.
    """
    # Normaliza para minúsculas para facilitar a comparação de palavras-chave.
    termo = conteudo.lower()
    if "jira" in termo or "ticket" in termo:
        return (
            "Perfeito. Registrei a solicitação e posso abrir um ticket no Jira "
            "com o resumo da conversa e os anexos relevantes."
        )
    if "log" in termo or "erro" in termo or "incidente" in termo:
        return (
            "Analisei o relato. Recomendo verificar os logs do serviço, a saúde do "
            "cache e as métricas de latência antes de escalar o incidente."
        )
    if "mensalidade" in termo or "financeiro" in termo:
        return (
            "Posso ajudar com o módulo financeiro. Informe o cliente ou o período "
            "desejado para eu resumir as mensalidades pendentes."
        )
    return (
        "Entendido. Registrei sua mensagem e posso encaminhá-la para a equipe "
        "responsável ou transformar o pedido em uma tarefa no backlog."
    )


class ProvedorSimulado(ProvedorIA):
    """Provedor determinístico baseado em regras de palavras-chave."""

    nome = "simulado"

    def gerar(
        self,
        mensagens: list[MensagemIA],
        config: ConfiguracaoGeracao,
    ) -> RespostaIA:
        """Responde à última mensagem do usuário usando as regras fixas.

        O system prompt e o histórico são ignorados de propósito: o objetivo é
        apenas simular o atendimento sem custo nem dependência externa.
        """
        inicio = time.perf_counter()
        ultima = next(
            (mensagem.conteudo for mensagem in reversed(mensagens) if mensagem.papel == "user"),
            "",
        )
        conteudo = gerar_resposta_simulada(ultima)
        latencia_ms = int((time.perf_counter() - inicio) * 1000)
        return RespostaIA(conteudo=conteudo, tokens_usados=None, latencia_ms=latencia_ms)
