"""Provedor de IA compatível com o contrato da API da OpenAI.

Funciona com qualquer serviço que exponha ``POST {base_url}/chat/completions``
no formato da OpenAI: OpenAI, Ollama (``/v1``), LM Studio, vLLM, Groq, entre
outros. A chave de API nunca é devolvida ao cliente em mensagens de erro.
"""

import time

import httpx
from fastapi import HTTPException, status

from app.services.ia.base import (
    ConfiguracaoGeracao,
    MensagemIA,
    ProvedorIA,
    RespostaIA,
)


class ProvedorOpenAICompativel(ProvedorIA):
    """Cliente HTTP mínimo para endpoints OpenAI-compatíveis."""

    nome = "openai_compativel"

    def __init__(self, base_url: str, api_key: str, timeout_segundos: float = 60.0) -> None:
        """Guarda a URL base, a chave e o timeout usado nas chamadas."""
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_segundos = timeout_segundos

    def gerar(
        self,
        mensagens: list[MensagemIA],
        config: ConfiguracaoGeracao,
    ) -> RespostaIA:
        """Chama o endpoint de chat completions e devolve o texto gerado.

        Raises:
            HTTPException: 502 quando o serviço não responde, retorna erro ou
                devolve um corpo fora do formato esperado.
        """
        payload = {
            "model": config.modelo,
            "messages": [
                {"role": mensagem.papel, "content": mensagem.conteudo}
                for mensagem in mensagens
            ],
            "temperature": config.temperatura,
            "top_p": config.top_p,
            "max_tokens": config.max_tokens,
        }

        inicio = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_segundos) as cliente:
                resposta = cliente.post(
                    f"{self.base_url}/chat/completions",
                    json=payload,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
        except httpx.HTTPError as exc:
            # O detalhe original pode conter a URL interna; o log fica a cargo
            # do chamador e o cliente recebe uma mensagem genérica.
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Não foi possível contatar o provedor de IA",
            ) from exc
        latencia_ms = int((time.perf_counter() - inicio) * 1000)

        if resposta.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"O provedor de IA respondeu com erro {resposta.status_code}",
            )

        try:
            dados = resposta.json()
            conteudo = dados["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Resposta inválida do provedor de IA",
            ) from exc

        tokens_usados = (dados.get("usage") or {}).get("total_tokens")
        return RespostaIA(
            conteudo=conteudo,
            tokens_usados=tokens_usados,
            latencia_ms=latencia_ms,
        )
