"""Router de chatbots, conversas, versões de configuração e atividade.

Gerencia o cadastro de chatbots (administração), a listagem/consulta de bots,
o histórico e envio de mensagens (produção e playground), a avaliação humana
das respostas, o versionamento da configuração e a trilha de atividade do bot.

Endpoints expostos (prefixo ``/api/chatbots``):
- ``POST /``                                  -> cria chatbot (ADMIN);
- ``GET /``                                   -> lista chatbots;
- ``PATCH /mensagens/{mensagem_id}/avaliacao`` -> avalia resposta;
- ``GET /{chatbot_id}``                       -> consulta chatbot;
- ``PATCH /{chatbot_id}``                     -> atualiza chatbot (ADMIN);
- ``DELETE /{chatbot_id}``                    -> exclui chatbot (ADMIN);
- ``GET /{chatbot_id}/mensagens``             -> histórico paginado por canal;
- ``POST /{chatbot_id}/mensagens``            -> envia mensagem e recebe resposta;
- ``DELETE /{chatbot_id}/mensagens``          -> limpa o canal (playground/produção);
- ``GET /{chatbot_id}/atividade``             -> trilha de auditoria do bot (ADMIN);
- ``GET /{chatbot_id}/versoes``               -> lista snapshots de configuração;
- ``POST /{chatbot_id}/versoes``              -> cria snapshot (ADMIN);
- ``POST /{chatbot_id}/versoes/{vid}/restaurar`` -> reaplica snapshot (ADMIN);
- ``POST /{chatbot_id}/versoes/{vid}/publicar``  -> marca versão vigente (ADMIN).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_perfis
from app.database import get_db
from app.model.usuario import Usuario
from app.schemas.auditoria_schema import AuditoriaResponse
from app.schemas.chatbot_schema import (
    AvaliacaoMensagemUpdate,
    CanalMensagem,
    ChatbotCreate,
    ChatbotResponse,
    ChatbotUpdate,
    ChatbotVersaoResponse,
    ChatMensagemResponse,
    ChatResposta,
    LimpezaResponse,
    MensagemCreate,
)
from app.schemas.common import Mensagem, Page
from app.services import auditoria_service, chatbot_service

# Prefixo e tag OpenAPI das rotas de chatbots.
router = APIRouter(prefix="/api/chatbots", tags=["Chatbots"])


def _registrar_atividade(
    db: Session,
    request: Request,
    usuario: Usuario,
    *,
    acao: str,
    entidade: str,
    entidade_id: int | None = None,
    chatbot_id: int | None = None,
    detalhes: dict | None = None,
) -> None:
    """Registra um evento de IA na auditoria sem nunca quebrar a ação principal."""
    auditoria_service.registrar_evento(
        db,
        usuario_id=usuario.id,
        ip=request.client.host if request.client else None,
        acao=acao,
        entidade=entidade,
        entidade_id=entidade_id,
        chatbot_id=chatbot_id,
        detalhes=detalhes,
    )


@router.post("/", response_model=ChatbotResponse, status_code=status.HTTP_201_CREATED)
def criar_chatbot(
    dados: ChatbotCreate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Cria um novo chatbot, registrando o usuário criador.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``ChatbotResponse`` criado (HTTP 201).
    """
    chatbot = chatbot_service.criar_chatbot(db, dados, usuario.id)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="criar",
        entidade="chatbot",
        entidade_id=chatbot.id,
        chatbot_id=chatbot.id,
        detalhes={"nome": chatbot.nome, "provedor": chatbot.provedor, "modelo": chatbot.modelo},
    )
    return chatbot


@router.get("/", response_model=Page[ChatbotResponse])
def listar_chatbots(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    busca: str | None = None,
    status_bot: str | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _: Usuario = Depends(get_current_user),
):
    """Lista chatbots com paginação, busca e filtro de status.

    O filtro de status é exposto como query ``status`` via ``alias``.
    ``skip``/``limit`` controlam a paginação (máximo de 500 por página).

    Autenticação: qualquer usuário autenticado.
    Retorno: ``Page[ChatbotResponse]``.
    """
    return chatbot_service.listar_chatbots(
        db, skip=skip, limit=limit, busca=busca, status_bot=status_bot
    )


# Rota estática declarada antes de ``/{chatbot_id}`` para não ser capturada
# pelo parâmetro dinâmico.
@router.patch("/mensagens/{mensagem_id}/avaliacao", response_model=ChatMensagemResponse)
def avaliar_mensagem(
    mensagem_id: int,
    dados: AvaliacaoMensagemUpdate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Avalia (👍/👎/neutro) ou limpa a avaliação de uma resposta do assistente.

    Somente o autor da mensagem ou um administrador pode avaliar.
    Autenticação: obrigatória.
    """
    mensagem = chatbot_service.avaliar_mensagem(db, mensagem_id, usuario, dados.avaliacao)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="avaliar",
        entidade="chat_mensagem",
        entidade_id=mensagem["id"],
        chatbot_id=mensagem["chatbot_id"],
        detalhes={"avaliacao": mensagem["avaliacao"]},
    )
    return mensagem


@router.get("/{chatbot_id}", response_model=ChatbotResponse)
def obter_chatbot(
    chatbot_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(get_current_user),
):
    """Consulta um chatbot pelo identificador.

    Autenticação: qualquer usuário autenticado.
    Retorno: ``ChatbotResponse`` ou HTTP 404 se não existir.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    return chatbot


@router.patch("/{chatbot_id}", response_model=ChatbotResponse)
def atualizar_chatbot(
    chatbot_id: int,
    dados: ChatbotUpdate,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Atualiza parcialmente um chatbot.

    Apenas campos enviados são aplicados (``exclude_unset=True``).
    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``ChatbotResponse`` atualizado; HTTP 404 se não existir.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    payload = dados.model_dump(exclude_unset=True)
    atualizado = chatbot_service.atualizar_chatbot(db, chatbot, payload)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="atualizar",
        entidade="chatbot",
        entidade_id=atualizado.id,
        chatbot_id=atualizado.id,
        detalhes={"campos": sorted(payload.keys())},
    )
    return atualizado


@router.delete("/{chatbot_id}", response_model=Mensagem)
def deletar_chatbot(
    chatbot_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Exclui um chatbot.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``Mensagem`` de confirmação; HTTP 404 se não existir.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    nome = chatbot.nome
    chatbot_service.deletar_chatbot(db, chatbot)
    # Sem chatbot_id: a linha de auditoria sobrevive à exclusão do bot.
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="excluir",
        entidade="chatbot",
        entidade_id=chatbot_id,
        detalhes={"nome": nome},
    )
    return Mensagem(mensagem="Chatbot excluído com sucesso")


@router.get("/{chatbot_id}/mensagens", response_model=Page[ChatMensagemResponse])
def listar_mensagens(
    chatbot_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    canal: CanalMensagem = Query("PRODUCAO"),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Lista o histórico de mensagens de um chatbot por canal, de forma paginada."""
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    return chatbot_service.listar_mensagens(db, chatbot_id, usuario, skip, limit, canal)


@router.post("/{chatbot_id}/mensagens", response_model=ChatResposta)
def enviar_mensagem(
    chatbot_id: int,
    dados: MensagemCreate,
    canal: CanalMensagem = Query("PRODUCAO"),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Envia uma mensagem do usuário ao chatbot e retorna a resposta gerada.

    A mensagem do usuário e a resposta do bot são persistidas pelo serviço,
    associadas ao usuário autenticado e ao canal informado. Use
    ``canal=PLAYGROUND`` para testes isolados do histórico real.

    Autenticação: obrigatória.
    Retorno: ``ChatResposta`` contendo a mensagem do usuário e a resposta;
    HTTP 404 se o chatbot não existir.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    mensagem_usuario, resposta = chatbot_service.enviar_mensagem(
        db, chatbot, usuario, dados.conteudo, canal
    )
    return ChatResposta(mensagem_usuario=mensagem_usuario, resposta=resposta)


@router.delete("/{chatbot_id}/mensagens", response_model=LimpezaResponse)
def limpar_mensagens(
    chatbot_id: int,
    request: Request,
    canal: CanalMensagem = Query("PRODUCAO"),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Limpa as mensagens de um canal.

    Membros removem apenas as próprias mensagens; administradores removem
    todas as mensagens do canal. Autenticação: obrigatória.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    removidas = chatbot_service.limpar_conversa(db, chatbot_id, usuario, canal)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="limpar",
        entidade="chat_mensagem",
        chatbot_id=chatbot_id,
        detalhes={"canal": canal, "removidas": removidas},
    )
    return LimpezaResponse(
        mensagem=f"{removidas} mensagem(ns) removida(s) do canal {canal}",
        removidas=removidas,
    )


@router.get("/{chatbot_id}/atividade", response_model=Page[AuditoriaResponse])
def listar_atividade(
    chatbot_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_perfis("ADMIN")),
):
    """Lista a trilha de auditoria específica do chatbot.

    Mostra alterações de configuração, versões, avaliações, limpezas e
    execuções de suíte ligadas a este bot. Restrito a administradores.

    Autenticação/permissão: exige perfil ADMIN.
    Retorno: ``Page[AuditoriaResponse]`` em ordem decrescente.
    """
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    pagina = auditoria_service.listar_auditorias(
        db, skip=skip, limit=limit, chatbot_id=chatbot_id
    )
    itens = [auditoria_service.serializar_auditoria(reg) for reg in pagina.items]
    return Page(items=itens, total=pagina.total, skip=pagina.skip, limit=pagina.limit)


@router.get("/{chatbot_id}/versoes", response_model=list[ChatbotVersaoResponse])
def listar_versoes(
    chatbot_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(get_current_user),
):
    """Lista os snapshots de configuração do chatbot, do mais novo ao mais antigo."""
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    return chatbot_service.listar_versoes(db, chatbot_id)


@router.post(
    "/{chatbot_id}/versoes",
    response_model=ChatbotVersaoResponse,
    status_code=status.HTTP_201_CREATED,
)
def criar_versao(
    chatbot_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Congela a configuração atual do chatbot em uma nova versão numerada."""
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    versao = chatbot_service.criar_versao(db, chatbot, usuario)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="criar_versao",
        entidade="chatbot_versao",
        entidade_id=versao.id,
        chatbot_id=chatbot_id,
        detalhes={"numero": versao.numero},
    )
    return versao


@router.post("/{chatbot_id}/versoes/{versao_id}/restaurar", response_model=ChatbotResponse)
def restaurar_versao(
    chatbot_id: int,
    versao_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Reaplica a configuração salva em uma versão anterior do chatbot."""
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    versao = chatbot_service.obter_versao(db, chatbot_id, versao_id)
    if not versao:
        raise HTTPException(status_code=404, detail="Versão não encontrada")
    restaurado = chatbot_service.restaurar_versao(db, chatbot, versao)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="restaurar_versao",
        entidade="chatbot_versao",
        entidade_id=versao.id,
        chatbot_id=chatbot_id,
        detalhes={"numero": versao.numero},
    )
    return restaurado


@router.post("/{chatbot_id}/versoes/{versao_id}/publicar", response_model=ChatbotVersaoResponse)
def publicar_versao(
    chatbot_id: int,
    versao_id: int,
    request: Request,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(require_perfis("ADMIN")),
):
    """Marca uma versão como a vigente/publicada do chatbot."""
    chatbot = chatbot_service.obter_chatbot(db, chatbot_id)
    if not chatbot:
        raise HTTPException(status_code=404, detail="Chatbot não encontrado")
    versao = chatbot_service.obter_versao(db, chatbot_id, versao_id)
    if not versao:
        raise HTTPException(status_code=404, detail="Versão não encontrada")
    publicada = chatbot_service.publicar_versao(db, chatbot_id, versao)
    _registrar_atividade(
        db,
        request,
        usuario,
        acao="publicar_versao",
        entidade="chatbot_versao",
        entidade_id=publicada.id,
        chatbot_id=chatbot_id,
        detalhes={"numero": publicada.numero},
    )
    return publicada
