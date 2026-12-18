"""Ponto de entrada da API Focus Solutions / Librarium.

Este modulo monta a aplicacao FastAPI: carrega as configuracoes, registra o
middleware de CORS, os tratadores de erros de banco, os endpoints de
healthcheck e todos os routers da aplicacao. Tambem define o ciclo de vida
(lifespan) responsavel por criar tabelas e garantir o administrador inicial.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import SessionLocal, get_db, init_db
from app.routers import (
    arquivo_router,
    assinatura_router,
    auditoria_router,
    auth_router,
    avaliacao_router,
    backlog_config_router,
    backlog_router,
    busca_router,
    categoria_router,
    chatbot_router,
    dashboard_router,
    empresa_router,
    link_router,
    mensalidade_cliente_router,
    notebook_router,
    notificacao_router,
    onboarding_router,
    plano_router,
    reuniao_router,
    setor_router,
    solicitacao_entrada_router,
    tarefa_pessoal_router,
    usuario_router,
)
from app.services import auth_service

# Configuracoes carregadas uma unica vez a partir das variaveis de ambiente.
settings = get_settings()

# Configuracao global de logs: nivel mais verboso em modo debug.
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("focus")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Executa rotinas de inicializacao antes de a API comecar a atender.

    Cria as tabelas quando ``auto_create_tables`` está habilitado e garante a
    existência do administrador inicial. Diferente da versão anterior, falhas
    agora interrompem o startup: subir sem banco ou sem admin gera uma API que
    parece saudável mas não atende requisições, difícil de diagnosticar.
    """
    # Criação automática das tabelas (somente em desenvolvimento, por padrão).
    if settings.auto_create_tables:
        init_db()
        logger.info("Tabelas verificadas/criadas com sucesso")

    # Garante que exista um usuário administrador para o primeiro acesso.
    with SessionLocal() as db:
        auth_service.criar_admin_inicial(db)
    logger.info("Administrador inicial verificado")

    # Pausa aqui enquanto a aplicacao atende; o codigo apos o yield rodaria no
    # desligamento (shutdown), mas nao ha rotinas de limpeza implementadas.
    yield


# Instancia principal do FastAPI, com titulo/versao vindos das configuracoes e
# o lifespan acima registrado para rodar as rotinas de startup/shutdown.
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API do sistema interno Focus Solutions / Librarium",
    lifespan=lifespan,
)

# CORS: libera o frontend configurado em CORS_ORIGINS. As origens vem das
# configuracoes para evitar abertura indiscriminada em producao.
# allow_credentials=True permite envio de cookies/credenciais; metodos e
# cabecalhos sao liberados integralmente (["*"]).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    """Converte violacoes de integridade do banco em respostas HTTP 409.

    Ocorre tipicamente em duplicidade de chaves unicas ou referencias a
    registros inexistentes. O caminho da requisicao e o erro sao logados em
    nivel de aviso, e o cliente recebe uma mensagem generica.
    """
    logger.warning("Erro de integridade em %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=409,
        content={"detail": "Registro duplicado ou referência inválida"},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    """Converte erros genericos de banco de dados em respostas HTTP 500.

    E um tratador de fallback para excecoes SQLAlchemy nao classificadas como
    IntegrityError. O erro completo e registrado no log do servidor, sem expor
    detalhes internos ao cliente.
    """
    logger.exception("Erro de banco de dados em %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno ao acessar o banco de dados"},
    )


@app.get("/health", tags=["Sistema"])
def health(db: Session = Depends(get_db)):
    """Healthcheck da aplicacao, incluindo a conectividade com o banco.

    Executa um ``SELECT 1`` para validar a conexão. O status HTTP acompanha o
    resultado (503 quando o banco falha) para que orquestradores e o frontend
    consigam detectar degradação sem precisar inspecionar o corpo da resposta.
    """
    try:
        db.execute(text("SELECT 1"))
        banco = "ok"
    except Exception:
        logger.exception("Falha no healthcheck do banco")
        banco = "erro"
    corpo = {
        "status": "ok" if banco == "ok" else "degradado",
        "ambiente": settings.environment,
        "versao": settings.app_version,
        "banco": banco,
    }
    return JSONResponse(
        status_code=200 if banco == "ok" else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=corpo,
    )


@app.get("/test-db", tags=["Sistema"])
def test_db_connection(db: Session = Depends(get_db)):
    """Endpoint auxiliar que testa a conexao direta com o banco.

    Endpoint de diagnóstico: detalhes do erro só são devolvidos quando
    ``DEBUG=true``. Em produção a resposta é genérica para não expor URLs,
    credenciais ou estrutura interna do banco.
    """
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "sucesso",
            "mensagem": "Conexão com o banco de dados estabelecida com sucesso!",
        }
    except Exception as exc:
        logger.exception("Falha no teste direto de conexão com o banco")
        if settings.debug:
            return {"status": "erro", "detalhe_erro": str(exc)}
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": "erro", "mensagem": "Falha ao acessar o banco de dados"},
        )


# Registro de todos os routers da aplicacao. Cada modulo agrupa os endpoints de
# um dominio; o prefixo e as tags ficam definidos no proprio APIRouter.
# categoria_router expoe dois routers: categorias e pastas.
app.include_router(auth_router.router)
app.include_router(usuario_router.router)
app.include_router(setor_router.router)
app.include_router(backlog_router.router)
app.include_router(backlog_config_router.router)
app.include_router(arquivo_router.router)
app.include_router(categoria_router.router)
app.include_router(categoria_router.pasta_router)
app.include_router(link_router.router)
app.include_router(reuniao_router.router)
app.include_router(tarefa_pessoal_router.router)
app.include_router(mensalidade_cliente_router.router)
app.include_router(chatbot_router.router)
app.include_router(avaliacao_router.router)
app.include_router(notebook_router.router)
app.include_router(notificacao_router.router)
app.include_router(auditoria_router.router)
app.include_router(empresa_router.router)
app.include_router(plano_router.router)
app.include_router(assinatura_router.router)
app.include_router(onboarding_router.router)
app.include_router(solicitacao_entrada_router.router)
app.include_router(dashboard_router.router)
app.include_router(busca_router.router)
