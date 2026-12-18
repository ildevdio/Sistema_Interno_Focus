"""Serviço de arquivos da biblioteca.

Centraliza o cadastro, a listagem paginada, o upload físico, a atualização,
o download e a exclusão de arquivos, validando vínculos com categorias e
pastas e aplicando os limites de tamanho configurados.
"""

import mimetypes
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.tenant import empresa_atual
from app.core.validators import validar_setor  # noqa: F401  (mantém utilitário disponível)
from app.model.biblioteca import Arquivo
from app.model.categoria import Categoria, Pasta
from app.schemas.arquivo_schema import ArquivoCreate
from app.services.common_service import montar_pagina, paginar

# Extensões aceitas no upload. A lista é deliberadamente conservadora: arquivos
# executáveis e scripts são vetores comuns de ataques mesmo quando o MIME é
# declarado como inofensivo pelo cliente.
EXTENSOES_PERMITIDAS = frozenset(
    {
        ".txt", ".csv", ".pdf", ".doc", ".docx", ".xls", ".xlsx",
        ".ppt", ".pptx", ".png", ".jpg", ".jpeg", ".gif", ".zip",
    }
)


def _caminho_seguro(caminho: str) -> Path:
    """Resolve um caminho garantindo que ele esteja dentro do diretório de upload.

    Aceita tanto caminhos absolutos (gravados pelos uploads atuais) quanto
    nomes relativos (usados no cadastro de metadados). Qualquer tentativa de
    ``..``, caminho absoluto externo ou symlink que saia do diretório é
    rejeitada com HTTP 400 antes de qualquer leitura/escrita em disco.

    Args:
        caminho: Valor persistido ou enviado pelo cliente.

    Returns:
        O ``Path`` absoluto e resolvido dentro de ``UPLOAD_DIR``.

    Raises:
        HTTPException: 400 quando o caminho aponta para fora do diretório permitido.
    """
    base = get_settings().upload_path.resolve()
    candidato = Path(caminho)
    if not candidato.is_absolute():
        candidato = base / candidato
    candidato = candidato.resolve()
    # ``candidato == base`` também é inválido: o registro deve apontar a um arquivo.
    if candidato == base or base not in candidato.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Caminho de arquivo fora do diretório permitido",
        )
    return candidato


def obter_arquivo(db: Session, arquivo_id: int) -> Arquivo | None:
    """Busca um arquivo pelo identificador, retornando None se não existir.

    Args:
        db: Sessão do SQLAlchemy usada para acesso ao banco.
        arquivo_id: Identificador primário do arquivo.

    Returns:
        A instância de ``Arquivo`` encontrada ou ``None`` quando o ID não existe.

    Raises:
        Nenhuma exceção é levantada explicitamente; eventuais erros de conexão
        com o banco são propagados pelo SQLAlchemy.
    """
    # db.get faz busca direta pela chave primária, sem montar uma query completa.
    return db.get(Arquivo, arquivo_id)


def listar_arquivos(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    busca: str | None = None,
    categoria: str | None = None,
    categoria_id: int | None = None,
    pasta_id: int | None = None,
    usuario_id: int | None = None,
):
    """Lista arquivos com paginação e filtros opcionais.

    Os filtros são combinados de forma aditiva (AND): cada parâmetro informado
    restringe ainda mais o conjunto de resultados.

    Args:
        db: Sessão do SQLAlchemy.
        skip: Quantidade de registros a ignorar (offset da paginação).
        limit: Quantidade máxima de registros a retornar.
        busca: Texto parcial para pesquisar no título (case-insensitive).
        categoria: Nome exato da categoria textual do arquivo.
        categoria_id: ID da categoria relacionada.
        pasta_id: ID da pasta relacionada.
        usuario_id: ID do usuário dono do arquivo.

    Returns:
        Um objeto ``Page`` contendo os itens da página e o total de registros
        que atendem aos filtros.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    # Base da consulta: todos os arquivos, sem filtros aplicados ainda.
    query = db.query(Arquivo)
    if busca:
        # ilike -> comparação case-insensitive usando curingas SQL (%texto%).
        query = query.filter(Arquivo.titulo.ilike(f"%{busca}%"))
    if categoria:
        # Filtro por nome textual da categoria (coluna legada/denormalizada).
        query = query.filter(Arquivo.categoria == categoria)
    if categoria_id is not None:
        # Filtro pelo vínculo relacional com Categoria.
        query = query.filter(Arquivo.categoria_id == categoria_id)
    if pasta_id is not None:
        # Filtro pelo vínculo relacional com Pasta.
        query = query.filter(Arquivo.pasta_id == pasta_id)
    if usuario_id is not None:
        # Filtro pelo dono do arquivo (usado para escopo por usuário).
        query = query.filter(Arquivo.usuario_id == usuario_id)

    # Ordena do upload mais recente para o mais antigo.
    query = query.order_by(Arquivo.data_upload.desc())
    # paginar executa o count total e aplica offset/limit na query.
    items, total = paginar(query, skip, limit)
    return montar_pagina(items, total, skip, limit)


def estatisticas_arquivos(db: Session) -> dict:
    total = db.query(func.count(Arquivo.id)).scalar() or 0
    tamanho = db.query(func.coalesce(func.sum(Arquivo.tamanho_bytes), 0)).scalar() or 0
    por_categoria = dict(
        db.query(Arquivo.categoria_id, func.count(Arquivo.id))
        .group_by(Arquivo.categoria_id)
        .all()
    )
    por_pasta = dict(
        db.query(Arquivo.pasta_id, func.count(Arquivo.id))
        .group_by(Arquivo.pasta_id)
        .all()
    )
    return {
        "total": total,
        "tamanho_bytes": tamanho,
        "por_categoria": {str(chave): valor for chave, valor in por_categoria.items()},
        "por_pasta": {str(chave): valor for chave, valor in por_pasta.items()},
    }


def _validar_categoria_pasta(db: Session, categoria_id: int | None, pasta_id: int | None) -> None:
    """Valida que a categoria e a pasta informadas existem no banco.

    Args:
        db: Sessão do SQLAlchemy.
        categoria_id: ID da categoria a validar (pode ser ``None``).
        pasta_id: ID da pasta a validar (pode ser ``None``).

    Returns:
        ``None`` quando os vínculos são válidos ou não foram informados.

    Raises:
        HTTPException: 404 quando a categoria ou a pasta não existem.
    """
    # Só consulta o banco quando um vínculo foi efetivamente informado.
    if categoria_id is not None and not db.get(Categoria, categoria_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Categoria não encontrada")
    if pasta_id is not None and not db.get(Pasta, pasta_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pasta não encontrada")


def _validar_extensao(caminho: Path) -> None:
    extensao = caminho.suffix.lower()
    if extensao not in EXTENSOES_PERMITIDAS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Extensão de arquivo não permitida: {extensao or 'sem extensão'}",
        )


def criar_arquivo(db: Session, arquivo_dto: ArquivoCreate, usuario_id: int) -> Arquivo:
    """Cadastra metadados de um arquivo já existente dentro de UPLOAD_DIR."""
    _validar_categoria_pasta(db, arquivo_dto.categoria_id, arquivo_dto.pasta_id)
    caminho_seguro = _caminho_seguro(arquivo_dto.caminho_arquivo)
    _validar_extensao(caminho_seguro)
    if not caminho_seguro.exists() or not caminho_seguro.is_file():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Arquivo não encontrado no diretório de upload",
        )
    tipo_mime = mimetypes.guess_type(caminho_seguro.name)[0] or "application/octet-stream"
    tamanho_bytes = caminho_seguro.stat().st_size
    novo_arquivo = Arquivo(
        titulo=arquivo_dto.titulo,
        categoria=arquivo_dto.categoria,
        categoria_id=arquivo_dto.categoria_id,
        pasta_id=arquivo_dto.pasta_id,
        caminho_arquivo=str(caminho_seguro),
        tipo_mime=tipo_mime,
        tamanho_bytes=tamanho_bytes,
        usuario_id=usuario_id,
    )
    db.add(novo_arquivo)
    db.commit()
    db.refresh(novo_arquivo)
    return novo_arquivo


def salvar_upload(
    db: Session,
    upload: UploadFile,
    titulo: str,
    usuario_id: int,
    categoria: str | None = None,
    categoria_id: int | None = None,
    pasta_id: int | None = None,
) -> Arquivo:
    """Grava fisicamente o conteúdo de um upload e cadastra seus metadados."""
    settings = get_settings()
    _validar_categoria_pasta(db, categoria_id, pasta_id)

    if not upload.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Arquivo sem nome")

    extensao = Path(upload.filename).suffix.lower()
    if extensao not in EXTENSOES_PERMITIDAS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Extensão de arquivo não permitida: {extensao or 'sem extensão'}",
        )
    nome_seguro = f"{uuid4().hex}{extensao}"
    # Cada empresa grava em sua pr�pria subpasta, isolando o armazenamento.
    empresa_id = empresa_atual(db)
    diretorio_empresa = (
        settings.upload_path / str(empresa_id) if empresa_id is not None else settings.upload_path
    )
    diretorio_empresa.mkdir(parents=True, exist_ok=True)
    destino = diretorio_empresa / nome_seguro

    tamanho = 0
    try:
        with destino.open("wb") as saida:
            while chunk := upload.file.read(1024 * 1024):
                tamanho += len(chunk)
                if tamanho > settings.max_upload_size_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"O arquivo excede o limite de {settings.max_upload_size_mb} MB",
                    )
                saida.write(chunk)
        # Limite de armazenamento do plano: se estourar, o binário é apagado.
        from app.services import assinatura_service

        assinatura_service.verificar_pode_armazenar(db, empresa_id, tamanho)
    except Exception:
        destino.unlink(missing_ok=True)
        raise

    tipo_mime = mimetypes.guess_type(destino.name)[0] or "application/octet-stream"

    arquivo = Arquivo(
        titulo=titulo,
        categoria=categoria,
        categoria_id=categoria_id,
        pasta_id=pasta_id,
        caminho_arquivo=str(destino),
        tipo_mime=tipo_mime,
        tamanho_bytes=tamanho,
        usuario_id=usuario_id,
    )
    db.add(arquivo)
    db.commit()
    db.refresh(arquivo)
    return arquivo


def atualizar_arquivo(db: Session, arquivo: Arquivo, dados: dict) -> Arquivo:
    if "categoria_id" in dados or "pasta_id" in dados:
        _validar_categoria_pasta(
            db,
            dados.get("categoria_id", arquivo.categoria_id),
            dados.get("pasta_id", arquivo.pasta_id),
        )
    dados.pop("caminho_arquivo", None)
    dados.pop("tipo_mime", None)
    dados.pop("tamanho_bytes", None)
    for campo, valor in dados.items():
        setattr(arquivo, campo, valor)
    db.commit()
    db.refresh(arquivo)
    return arquivo


def caminho_para_download(arquivo: Arquivo) -> Path:
    """Resolve e valida o caminho físico do arquivo para download.

    Args:
        arquivo: Instância de ``Arquivo`` com o caminho armazenado.

    Returns:
        O ``Path`` do arquivo físico existente.

    Raises:
        HTTPException: 404 quando o arquivo físico não existe no servidor.
    """
    caminho = _caminho_seguro(arquivo.caminho_arquivo)
    # Confere se o caminho aponta para um arquivo regular existente.
    if not caminho.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Arquivo físico não encontrado no servidor",
        )
    return caminho


def deletar_arquivo(db: Session, arquivo: Arquivo) -> None:
    """Remove o registro do banco e o arquivo físico correspondente.

    Args:
        db: Sessão do SQLAlchemy.
        arquivo: Instância de ``Arquivo`` a ser removida.

    Returns:
        ``None``.

    Raises:
        Erros de banco são propagados; a remoção do arquivo físico ignora
        ausência do mesmo (``missing_ok=True``).
    """
    caminho = _caminho_seguro(arquivo.caminho_arquivo)
    # Remove primeiro o registro; só apaga do disco após o commit bem-sucedido.
    db.delete(arquivo)
    db.commit()
    caminho.unlink(missing_ok=True)
