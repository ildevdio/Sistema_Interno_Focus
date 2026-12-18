"""Schemas Pydantic de chatbots e suas conversas.

Cobre o cadastro/atualização de chatbots, o envio de mensagens pelo
usuário, o registro de mensagens (usuário/assistente) e o par
pergunta/resposta retornado em uma interação.

A semântica de ``status`` foi unificada aqui: os quatro valores usam o mesmo
``Literal`` na criação, na atualização e na resposta. A regra de negócio é
simples — somente ``OFFLINE`` impede o envio de mensagens; ``IDLE`` também
pode conversar.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.partial import PartialUpdate

# Estados possíveis de um chatbot, usados em criação, atualização e resposta.
# ACTIVE e ONLINE são sinônimos históricos de "disponível"; IDLE significa
# "disponível, aguardando uma pergunta" e OFFLINE é o único estado bloqueante.
StatusChatbot = Literal["ACTIVE", "ONLINE", "IDLE", "OFFLINE"]
# Papéis possíveis em uma mensagem de conversa.
PapelMensagem = Literal["USER", "ASSISTANT"]
# Provedores de IA aceitos na configuração do chatbot.
ProvedorIA = Literal["simulado", "openai_compativel"]
# Canais de conversa: produção (histórico real) ou playground (teste efêmero).
CanalMensagem = Literal["PRODUCAO", "PLAYGROUND"]

# Espelho dos Literals acima para validações feitas na camada de serviço (por
# exemplo, quando o PATCH é chamado diretamente, sem passar pelo FastAPI).
STATUS_CHATBOT_VALIDOS: frozenset[str] = frozenset(
    {"ACTIVE", "ONLINE", "IDLE", "OFFLINE"}
)
PROVEDORES_IA_VALIDOS: frozenset[str] = frozenset({"simulado", "openai_compativel"})

# DECISÃO DE COMPATIBILIDADE: o dashboard (fora do escopo desta alteração)
# conta como "ativos" apenas ACTIVE e ONLINE. Mantemos essa tupla pública para
# documentar/centralizar o critério antigo e permitir uma futura unificação
# sem alterar o indicador exibido hoje. IDLE conversa normalmente, mas segue
# fora dessa contagem por decisão de compatibilidade com o frontend atual.
STATUS_ATIVOS_DASHBOARD: tuple[StatusChatbot, ...] = ("ACTIVE", "ONLINE")


def status_aceita_mensagens(status: str) -> bool:
    """Informa se um chatbot pode receber mensagens no status informado.

    A regra é intencionalmente negativa: qualquer status diferente de
    ``OFFLINE`` aceita mensagens. Assim, ``IDLE`` (e também um valor legado
    ainda não normalizado no banco) continua podendo conversar, exatamente
    como o serviço já fazia.

    Args:
        status: Status persistido no chatbot.

    Returns:
        ``True`` para ACTIVE/ONLINE/IDLE; ``False`` somente para OFFLINE.
    """
    # Bloqueio explícito e exclusivo de OFFLINE; não há outras restrições.
    return status != "OFFLINE"


class ChatbotCreate(BaseModel):
    """Payload de entrada para criação de um chatbot."""

    nome: str = Field(min_length=2, max_length=120)
    descricao: Optional[str] = Field(default=None, max_length=255)
    # Versão do bot; padrão "v1.0" quando não informada.
    versao: str = Field(default="v1.0", max_length=30)
    # Status inicial; padrão "OFFLINE". ACTIVE/ONLINE/IDLE não exigem
    # tratamento especial na criação e todos aceitam mensagens depois.
    status: StatusChatbot = "OFFLINE"
    # Modelo de IA utilizado; padrão "gpt-4o".
    modelo: str = Field(default="gpt-4o", max_length=80)
    # Provedor: simulado (regras locais) ou openai_compativel (API real).
    provedor: ProvedorIA = "simulado"
    # Persona/doutrina enviada como mensagem de sistema.
    system_prompt: Optional[str] = Field(default=None, max_length=8000)
    # Parâmetros de geração.
    temperatura: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=1.0, ge=0, le=1)
    max_tokens: int = Field(default=512, ge=1, le=32000)


class ChatbotResponse(BaseModel):
    """Modelo de saída com os dados de um chatbot."""

    id: int
    nome: str
    descricao: Optional[str] = None
    versao: str
    status: StatusChatbot
    modelo: str
    provedor: ProvedorIA
    system_prompt: Optional[str] = None
    temperatura: float
    top_p: float
    max_tokens: int
    # Data/hora de criação do registro.
    data_criacao: datetime
    # Usuário que criou o chatbot.
    criador_id: int

    # MIGRAÇÃO PYDANTIC V2: ``class Config`` substituído por ``model_config``.
    # Mantém a leitura de atributos dos objetos ``Chatbot``/``ChatMensagem``
    # nas respostas, sem avisos de depreciação do Pydantic 2.x.
    model_config = ConfigDict(from_attributes=True)


class ChatbotUpdate(PartialUpdate):
    """Payload de atualização parcial de um chatbot."""

    # Apenas descrição e system_prompt são nullable no modelo; status/versão/
    # modelo/parâmetros devem continuar com valores válidos, então não entram
    # na lista de campos limpáveis.
    campos_limpaveis = frozenset({"descricao", "system_prompt"})

    nome: Optional[str] = Field(default=None, min_length=2, max_length=120)
    descricao: Optional[str] = Field(default=None, max_length=255)
    versao: Optional[str] = Field(default=None, max_length=30)
    # Mesmo Literal da criação/resposta: trocar para IDLE não desativa o bot;
    # apenas OFFLINE bloqueia o envio de mensagens.
    status: Optional[StatusChatbot] = None
    modelo: Optional[str] = Field(default=None, max_length=80)
    provedor: Optional[ProvedorIA] = None
    system_prompt: Optional[str] = Field(default=None, max_length=8000)
    temperatura: Optional[float] = Field(default=None, ge=0, le=2)
    top_p: Optional[float] = Field(default=None, ge=0, le=1)
    max_tokens: Optional[int] = Field(default=None, ge=1, le=32000)


class MensagemCreate(BaseModel):
    """Payload com o conteúdo da mensagem enviada pelo usuário."""

    # Texto da mensagem, entre 1 e 4000 caracteres.
    conteudo: str = Field(min_length=1, max_length=4000)


class ChatMensagemResponse(BaseModel):
    """Modelo de saída de uma mensagem persistida da conversa."""

    id: int
    # Chatbot ao qual a mensagem pertence.
    chatbot_id: int
    # Usuário autor da mensagem.
    usuario_id: int
    usuario_nome: Optional[str] = None
    # Papel da mensagem: usuário ou assistente.
    papel: PapelMensagem
    conteudo: str
    # Canal da conversa (produção ou playground).
    canal: CanalMensagem
    # Avaliação humana (-1, 0, 1) ou None.
    avaliacao: Optional[int] = None
    # Métricas da geração, quando aplicáveis.
    latencia_ms: Optional[int] = None
    tokens_usados: Optional[int] = None
    # Data/hora de criação da mensagem.
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class AvaliacaoMensagemUpdate(BaseModel):
    """Payload para avaliar (ou limpar a avaliação de) uma resposta."""

    # -1 = ruim, 0 = neutra, 1 = boa; None remove a avaliação.
    avaliacao: Optional[Literal[-1, 0, 1]] = None


class ChatbotVersaoResponse(BaseModel):
    """Snapshot de configuração de um chatbot."""

    id: int
    chatbot_id: int
    numero: int
    config: dict
    publicada: bool
    criada_em: datetime
    criada_por_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class LimpezaResponse(BaseModel):
    """Resultado da limpeza de uma conversa."""

    mensagem: str
    removidas: int


class ChatResposta(BaseModel):
    """Par formado pela mensagem do usuário e pela resposta do assistente."""

    # Mensagem original enviada pelo usuário.
    mensagem_usuario: ChatMensagemResponse
    # Mensagem gerada pelo assistente em resposta.
    resposta: ChatMensagemResponse
