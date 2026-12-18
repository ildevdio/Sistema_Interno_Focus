"""Serviço de chatbots.

Gerencia o cadastro e a listagem de chatbots, o histórico de mensagens, o
envio de mensagens via provedor de IA (real ou simulado), o playground
isolado do histórico de produção, a avaliação humana das respostas e o
versionamento da configuração de cada bot.
"""

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.model.chatbot import ChatMensagem, Chatbot, ChatbotVersao
from app.model.usuario import Usuario
from app.schemas.chatbot_schema import (
    PROVEDORES_IA_VALIDOS,
    STATUS_CHATBOT_VALIDOS,
    ChatbotCreate,
    status_aceita_mensagens,
)
from app.services.common_service import montar_pagina, paginar
from app.services.ia.base import MensagemIA
from app.services.ia.factory import montar_configuracao, obter_provedor

# Canais aceitos no envio/consulta de mensagens.
CANAIS_VALIDOS = frozenset({"PRODUCAO", "PLAYGROUND"})
CANAL_PADRAO = "PRODUCAO"

# Campos do chatbot incluídos nos snapshots de versão.
CAMPOS_CONFIG_VERSAO = (
    "nome",
    "descricao",
    "versao",
    "status",
    "modelo",
    "provedor",
    "system_prompt",
    "temperatura",
    "top_p",
    "max_tokens",
)


def _validar_status(status_bot: object) -> None:
    """Reforça a validação do status mesmo fora da camada de schemas.

    O ``Literal`` de ``chatbot_schema`` já garante valores válidos nas
    requisições HTTP; esta checagem cobre chamadas diretas ao serviço e
    impede que um status arbitrário seja gravado no banco. Não há regras
    especiais por status: ACTIVE, ONLINE e IDLE são todos aceitos na criação,
    e somente OFFLINE bloqueia mensagens.

    Args:
        status_bot: Valor a ser validado (``None`` significa "não enviado").

    Returns:
        ``None`` quando o valor é válido ou ausente.

    Raises:
        HTTPException: 422 para status fora dos quatro valores permitidos.
    """
    if status_bot is not None and (
        not isinstance(status_bot, str) or status_bot not in STATUS_CHATBOT_VALIDOS
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Status de chatbot inválido",
        )


def _validar_provedor(provedor: object) -> None:
    """Garante que o provedor informado é um dos suportados (mesma regra do Literal)."""
    if provedor is not None and (
        not isinstance(provedor, str) or provedor not in PROVEDORES_IA_VALIDOS
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provedor de IA inválido",
        )


def _validar_canal(canal: str) -> str:
    """Normaliza e valida o canal, aceitando maiúsculas/minúsculas."""
    normalizado = (canal or CANAL_PADRAO).strip().upper()
    if normalizado not in CANAIS_VALIDOS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Canal inválido: use PRODUCAO ou PLAYGROUND",
        )
    return normalizado


def obter_chatbot(db: Session, chatbot_id: int) -> Chatbot | None:
    """Busca um chatbot pelo ID.

    Args:
        db: Sessão do SQLAlchemy.
        chatbot_id: Identificador primário do chatbot.

    Returns:
        O chatbot encontrado ou ``None``.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    return db.get(Chatbot, chatbot_id)


def listar_chatbots(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    busca: str | None = None,
    status_bot: str | None = None,
):
    """Lista chatbots com busca por texto, filtro de status e paginação.

    Args:
        db: Sessão do SQLAlchemy.
        skip: Offset da paginação.
        limit: Máximo de chatbots retornados.
        busca: Texto parcial pesquisado em nome e descrição.
        status_bot: Status exato do chatbot.

    Returns:
        Um objeto ``Page`` com os chatbots e o total filtrado.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    query = db.query(Chatbot)
    if busca:
        termo = f"%{busca}%"
        # Pesquisa no nome OU na descrição, sem diferenciar maiúsculas.
        query = query.filter(Chatbot.nome.ilike(termo) | Chatbot.descricao.ilike(termo))
    if status_bot:
        query = query.filter(Chatbot.status == status_bot)
    query = query.order_by(Chatbot.nome)
    items, total = paginar(query, skip, limit)
    return montar_pagina(items, total, skip, limit)


def criar_chatbot(db: Session, dados: ChatbotCreate, criador_id: int) -> Chatbot:
    """Cria um novo chatbot.

    Args:
        db: Sessão do SQLAlchemy.
        dados: Dados de criação do chatbot.
        criador_id: ID do usuário criador.

    Returns:
        O chatbot persistido e recarregado do banco.

    Raises:
        HTTPException: 422 quando status ou provedor não são valores válidos.
        Erros de banco são propagados.
    """
    # Validação extra da consistência do status. Não existe tratamento
    # diferenciado para ONLINE/ACTIVE/IDLE: todos são criados normalmente.
    _validar_status(dados.status)
    _validar_provedor(dados.provedor)
    chatbot = Chatbot(
        nome=dados.nome,
        descricao=dados.descricao,
        versao=dados.versao,
        status=dados.status,
        modelo=dados.modelo,
        provedor=dados.provedor,
        system_prompt=dados.system_prompt,
        temperatura=dados.temperatura,
        top_p=dados.top_p,
        max_tokens=dados.max_tokens,
        criador_id=criador_id,
    )
    db.add(chatbot)
    db.commit()
    db.refresh(chatbot)
    return chatbot


def atualizar_chatbot(db: Session, chatbot: Chatbot, dados: dict) -> Chatbot:
    """Atualiza parcialmente um chatbot.

    Args:
        db: Sessão do SQLAlchemy.
        chatbot: Chatbot já carregado que será modificado.
        dados: Campos a alterar.

    Returns:
        O chatbot atualizado e recarregado do banco.

    Raises:
        HTTPException: 422 quando status ou provedor enviados são inválidos.
        Erros de banco são propagados.
    """
    # Se o status foi alterado, valida antes de aplicar. Trocar para IDLE
    # continua permitindo conversas; somente OFFLINE desativa o atendimento.
    if "status" in dados:
        _validar_status(dados["status"])
    if "provedor" in dados:
        _validar_provedor(dados["provedor"])
    # Aplica dinamicamente cada campo recebido.
    for campo, valor in dados.items():
        setattr(chatbot, campo, valor)
    db.commit()
    db.refresh(chatbot)
    return chatbot


def deletar_chatbot(db: Session, chatbot: Chatbot) -> None:
    """Remove um chatbot do banco.

    Args:
        db: Sessão do SQLAlchemy.
        chatbot: Chatbot a ser removido.

    Returns:
        ``None``.

    Raises:
        Erros de banco/integridade são propagados.
    """
    db.delete(chatbot)
    db.commit()


def _serializar_mensagem(mensagem: ChatMensagem) -> dict:
    """Converte uma mensagem ORM no dicionário aceito pelo schema de resposta."""
    return {
        "id": mensagem.id,
        "chatbot_id": mensagem.chatbot_id,
        "usuario_id": mensagem.usuario_id,
        "usuario_nome": getattr(getattr(mensagem, "usuario", None), "nome_completo", None),
        "papel": mensagem.papel,
        "conteudo": mensagem.conteudo,
        "canal": mensagem.canal or CANAL_PADRAO,
        "avaliacao": mensagem.avaliacao,
        "latencia_ms": mensagem.latencia_ms,
        "tokens_usados": mensagem.tokens_usados,
        "criado_em": mensagem.criado_em,
    }


def _serializar_pagina_mensagens(items: list[ChatMensagem], total: int, skip: int, limit: int):
    pagina = montar_pagina(items, total, skip, limit)
    pagina.items = [_serializar_mensagem(item) for item in items]
    return pagina


def listar_mensagens(
    db: Session,
    chatbot_id: int,
    usuario: Usuario,
    skip: int = 0,
    limit: int = 100,
    canal: str = CANAL_PADRAO,
):
    """Lista o histórico de mensagens de um chatbot em ordem cronológica.

    Membros visualizam apenas as próprias mensagens. Administradores visualizam
    todas as mensagens do chatbot. O canal (produção/playground) sempre filtra
    a consulta, evitando que testes apareçam no histórico real.
    """
    canal_normalizado = _validar_canal(canal)
    query = (
        db.query(ChatMensagem)
        .options(joinedload(ChatMensagem.usuario))
        .filter(
            ChatMensagem.chatbot_id == chatbot_id,
            ChatMensagem.canal == canal_normalizado,
        )
    )
    if usuario.perfil != "ADMIN":
        query = query.filter(ChatMensagem.usuario_id == usuario.id)
    query = query.order_by(ChatMensagem.criado_em)
    items, total = paginar(query, skip, limit)
    return _serializar_pagina_mensagens(items, total, skip, limit)


def _historico_para_ia(
    db: Session,
    chatbot_id: int,
    usuario_id: int,
    canal: str,
    limite: int,
) -> list[ChatMensagem]:
    """Carrega as últimas mensagens do usuário no canal, em ordem cronológica.

    O contexto é sempre isolado por usuário e por canal: conversas de outras
    pessoas (ou do playground) nunca alimentam a geração atual.
    """
    mensagens = (
        db.query(ChatMensagem)
        .filter(
            ChatMensagem.chatbot_id == chatbot_id,
            ChatMensagem.usuario_id == usuario_id,
            ChatMensagem.canal == canal,
        )
        .order_by(ChatMensagem.criado_em.desc(), ChatMensagem.id.desc())
        .limit(limite)
        .all()
    )
    return list(reversed(mensagens))


def _montar_mensagens_ia(
    chatbot: Chatbot,
    historico: list[ChatMensagem],
    conteudo: str,
) -> list[MensagemIA]:
    """Monta a lista de mensagens enviada ao provedor.

    A ordem é: system prompt do bot (doutrina), histórico recente do canal e,
    por fim, a mensagem atual do usuário.
    """
    mensagens: list[MensagemIA] = []
    if chatbot.system_prompt:
        mensagens.append(MensagemIA(papel="system", conteudo=chatbot.system_prompt))
    for mensagem in historico:
        papel = "user" if mensagem.papel == "USER" else "assistant"
        mensagens.append(MensagemIA(papel=papel, conteudo=mensagem.conteudo))
    mensagens.append(MensagemIA(papel="user", conteudo=conteudo))
    return mensagens


def enviar_mensagem(
    db: Session,
    chatbot: Chatbot,
    usuario: Usuario,
    conteudo: str,
    canal: str = CANAL_PADRAO,
) -> tuple[dict, dict]:
    """Registra a mensagem do usuário e gera/persiste a resposta do chatbot.

    O provedor de IA é resolvido pela configuração do chatbot (simulado ou
    OpenAI-compatível). A mensagem e a resposta só são persistidas quando a
    geração funciona; falhas do provedor retornam erro sem sujar o histórico.

    Args:
        db: Sessão do SQLAlchemy.
        chatbot: Chatbot que receberá a mensagem.
        usuario: Usuário autenticado autor da mensagem.
        conteudo: Texto enviado.
        canal: PRODUCAO (histórico real) ou PLAYGROUND (teste efêmero).

    Returns:
        Tupla ``(mensagem_usuario, resposta)`` já serializadas.

    Raises:
        HTTPException: 409 quando o chatbot está offline; 502/503 quando o
            provedor falha ou não está configurado.
    """
    canal_normalizado = _validar_canal(canal)
    if not status_aceita_mensagens(chatbot.status):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este chatbot está offline",
        )

    settings = get_settings()
    historico = _historico_para_ia(
        db,
        chatbot_id=chatbot.id,
        usuario_id=usuario.id,
        canal=canal_normalizado,
        limite=settings.ia_contexto_mensagens,
    )
    mensagens = _montar_mensagens_ia(chatbot, historico, conteudo)
    resposta_ia = obter_provedor(chatbot).gerar(mensagens, montar_configuracao(chatbot))

    mensagem_usuario = ChatMensagem(
        chatbot_id=chatbot.id,
        usuario_id=usuario.id,
        papel="USER",
        conteudo=conteudo,
        canal=canal_normalizado,
    )
    db.add(mensagem_usuario)
    db.flush()

    resposta = ChatMensagem(
        chatbot_id=chatbot.id,
        usuario_id=usuario.id,
        papel="ASSISTANT",
        conteudo=resposta_ia.conteudo,
        canal=canal_normalizado,
        latencia_ms=resposta_ia.latencia_ms,
        tokens_usados=resposta_ia.tokens_usados,
    )
    db.add(resposta)
    db.commit()
    db.refresh(mensagem_usuario)
    db.refresh(resposta)
    mensagem_usuario.usuario = usuario
    resposta.usuario = usuario
    return _serializar_mensagem(mensagem_usuario), _serializar_mensagem(resposta)


def limpar_conversa(
    db: Session,
    chatbot_id: int,
    usuario: Usuario,
    canal: str = CANAL_PADRAO,
) -> int:
    """Apaga as mensagens de um canal, devolvendo quantas foram removidas.

    Membros apagam apenas as próprias mensagens; administradores apagam todas
    as mensagens do canal. É o botão "limpar" do playground e da conversa.

    Args:
        db: Sessão do SQLAlchemy.
        chatbot_id: Chatbot alvo.
        usuario: Usuário autenticado.
        canal: Canal cujo histórico será removido.

    Returns:
        Número de mensagens removidas.

    Raises:
        HTTPException: 422 para canal inválido.
    """
    canal_normalizado = _validar_canal(canal)
    query = db.query(ChatMensagem).filter(
        ChatMensagem.chatbot_id == chatbot_id,
        ChatMensagem.canal == canal_normalizado,
    )
    if usuario.perfil != "ADMIN":
        query = query.filter(ChatMensagem.usuario_id == usuario.id)
    removidas = query.delete(synchronize_session=False)
    db.commit()
    return int(removidas)


def avaliar_mensagem(
    db: Session,
    mensagem_id: int,
    usuario: Usuario,
    avaliacao: int | None,
) -> dict:
    """Grava (ou remove) a avaliação humana de uma resposta do assistente.

    Args:
        db: Sessão do SQLAlchemy.
        mensagem_id: Mensagem a ser avaliada.
        usuario: Usuário autenticado.
        avaliacao: -1, 0, 1 ou ``None`` para limpar.

    Returns:
        A mensagem serializada com a nova avaliação.

    Raises:
        HTTPException: 404 se a mensagem não existir; 422 se a mensagem não
            for do assistente; 403 se o usuário não for o autor nem admin.
    """
    mensagem = db.get(ChatMensagem, mensagem_id)
    if not mensagem:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Mensagem não encontrada"
        )
    if mensagem.papel != "ASSISTANT":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Somente respostas do assistente podem ser avaliadas",
        )
    if usuario.perfil != "ADMIN" and mensagem.usuario_id != usuario.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para avaliar esta mensagem",
        )
    mensagem.avaliacao = avaliacao
    db.commit()
    db.refresh(mensagem)
    return _serializar_mensagem(mensagem)


def _snapshot_config(chatbot: Chatbot) -> dict:
    """Captura a configuração atual do bot em um dicionário serializável."""
    return {campo: getattr(chatbot, campo) for campo in CAMPOS_CONFIG_VERSAO}


def listar_versoes(db: Session, chatbot_id: int) -> list[ChatbotVersao]:
    """Lista as versões de configuração do chatbot, da mais recente para a mais antiga."""
    return (
        db.query(ChatbotVersao)
        .filter(ChatbotVersao.chatbot_id == chatbot_id)
        .order_by(ChatbotVersao.numero.desc())
        .all()
    )


def obter_versao(db: Session, chatbot_id: int, versao_id: int) -> ChatbotVersao | None:
    """Busca uma versão específica garantindo que pertence ao chatbot informado."""
    return (
        db.query(ChatbotVersao)
        .filter(
            ChatbotVersao.id == versao_id,
            ChatbotVersao.chatbot_id == chatbot_id,
        )
        .first()
    )


def criar_versao(db: Session, chatbot: Chatbot, usuario: Usuario) -> ChatbotVersao:
    """Cria um snapshot numerado da configuração atual do chatbot."""
    ultimo_numero = (
        db.query(func.max(ChatbotVersao.numero))
        .filter(ChatbotVersao.chatbot_id == chatbot.id)
        .scalar()
        or 0
    )
    versao = ChatbotVersao(
        chatbot_id=chatbot.id,
        numero=int(ultimo_numero) + 1,
        config=_snapshot_config(chatbot),
        publicada=False,
        criada_por_id=usuario.id,
    )
    db.add(versao)
    db.commit()
    db.refresh(versao)
    return versao


def restaurar_versao(db: Session, chatbot: Chatbot, versao: ChatbotVersao) -> Chatbot:
    """Reaplica no chatbot a configuração salva em uma versão."""
    for campo, valor in (versao.config or {}).items():
        if campo in CAMPOS_CONFIG_VERSAO:
            setattr(chatbot, campo, valor)
    db.commit()
    db.refresh(chatbot)
    return chatbot


def publicar_versao(db: Session, chatbot_id: int, versao: ChatbotVersao) -> ChatbotVersao:
    """Marca uma versão como publicada, desmarcando as demais do chatbot."""
    db.query(ChatbotVersao).filter(
        ChatbotVersao.chatbot_id == chatbot_id,
        ChatbotVersao.id != versao.id,
    ).update({"publicada": False}, synchronize_session=False)
    versao.publicada = True
    db.commit()
    db.refresh(versao)
    return versao
