"""Configurações centralizadas da aplicação.

Define os parâmetros lidos de variáveis de ambiente e do arquivo .env,
incluindo banco de dados, autenticação, CORS e uploads.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Agrupa todas as configurações da API carregadas do ambiente."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Sistema Focus API"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api"

    database_url: str = "postgresql://postgres:postgres@localhost:5432/sistema_focus_db"

    # Parâmetros usados na geração e validação dos tokens JWT.
    secret_key: str = "troque-esta-chave-em-producao"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Diretório e limite de tamanho para arquivos enviados.
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 25

    # Por padrão o schema é gerenciado pelo Alembic. Habilite apenas em
    # desenvolvimento/ambientes descartáveis para criar tabelas no startup.
    auto_create_tables: bool = False

    # Dados do administrador inicial criado na primeira execução.
    first_admin_email: str = ""
    first_admin_password: str = ""
    first_admin_nome: str = "Administrador"

    # URL pública do frontend, usada nos links de convite/reset de senha.
    frontend_url: str = "http://localhost:5173"

    # Dias de trial gratuito concedidos a cada nova empresa.
    trial_dias: int = 14

    # Integrações externas (e-shop e SyDesk). Os tokens ficam sempre no
    # ambiente/.env, nunca no código ou no banco.
    eshop_api_url: str = "https://e-shop-bcei.onrender.com"
    eshop_api_token: str = ""
    sydesk_api_url: str = ""
    sydesk_api_token: str = ""

    # Envio de e-mail (convites e recuperação de senha). Sem SMTP_HOST
    # configurado, as mensagens apenas são registradas no log.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "no-reply@focus-solutions.tech"
    smtp_tls: bool = True

    # Integração com provedores de IA usados pelos chatbots.
    # "simulado" não consome rede; "openai_compativel" cobre OpenAI, Ollama,
    # LM Studio, vLLM e qualquer serviço com o mesmo contrato HTTP.
    ia_provedor_padrao: str = "simulado"
    ia_base_url: str = "https://api.openai.com/v1"
    ia_api_key: str = ""
    ia_timeout_segundos: float = 60.0
    ia_max_tokens_padrao: int = 512
    # Quantas mensagens anteriores do mesmo canal entram como contexto.
    ia_contexto_mensagens: int = 20

    @model_validator(mode="after")
    def validar_configuracao_de_producao(self) -> "Settings":
        """Impede configurações inseguras quando a aplicação roda em produção.

        Em produção a chave JWT precisa ser longa, única e diferente do placeholder;
        além disso, o schema do banco deve vir de migrações, não da criação
        automática feita no ``lifespan``. A validação falha no carregamento das
        configurações, evitando que a API suba com uma configuração vulnerável.
        """
        if self.environment.strip().lower() not in {"producao", "production", "prod"}:
            return self

        chave_insegura = self.secret_key.strip().lower() in {
            "",
            "troque-esta-chave-em-producao",
            "chave-de-teste-com-mais-de-32-caracteres",
            "troque-por-uma-chave-aleatoria-com-no-minimo-32-caracteres",
        }
        if chave_insegura or len(self.secret_key) < 32:
            raise ValueError(
                "SECRET_KEY deve ter ao menos 32 caracteres e não pode ser o valor padrão em produção"
            )
        if self.auto_create_tables:
            raise ValueError(
                "AUTO_CREATE_TABLES deve ser false em produção; aplique as migrações do Alembic"
            )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        """Retorna as origens de CORS como uma lista, removendo espaços vazios."""
        return [origem.strip() for origem in self.cors_origins.split(",") if origem.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        """Converte o limite de upload de megabytes para bytes."""
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        """Retorna o diretório de upload, criando-o caso ainda não exista."""
        caminho = Path(self.upload_dir)
        caminho.mkdir(parents=True, exist_ok=True)
        return caminho


@lru_cache
def get_settings() -> Settings:
    """Retorna uma instância única e em cache das configurações."""
    return Settings()
