"""Serviço de busca global.

Executa consultas de texto parcial em múltiplos módulos do sistema (arquivos,
links, backlog, reuniões, notebooks, tarefas, mensalidades, usuários,
notificações, categorias, pastas e setores) e agrega os resultados em uma
resposta única, respeitando o perfil do usuário.

Todas as buscas são feitas com uma consulta SQL por entidade (sem iterar sobre
relacionamentos), evitando o problema de N+1. Cada entidade é limitada a
``limite`` registros e, ao final, a lista agregada recebe o limite global.
"""

from sqlalchemy.orm import Session

from app.model.agenda import MensalidadeCliente, Reuniao, TarefaPessoal
from app.model.backlog import ItemBacklog
from app.model.biblioteca import Arquivo, Link
from app.model.categoria import Categoria, Pasta
from app.model.notebook import Notebook
from app.model.notificacao import Notificacao
from app.model.setor import Setor
from app.model.usuario import Usuario
from app.schemas.busca_schema import RespostaBusca, ResultadoBusca


def buscar(db: Session, termo: str, limite: int, usuario: Usuario) -> RespostaBusca:
    """Busca global por um termo em vários módulos.

    Cada entidade contribui com no máximo ``limite`` resultados. Alguns tipos
    são restritos: tarefas e notificações são sempre do próprio usuário; dados
    financeiros e de colaboradores só aparecem para administradores.
    Categorias, pastas e setores são estruturas compartilhadas e, portanto,
    visíveis a qualquer usuário autenticado.

    Args:
        db: Sessão do SQLAlchemy.
        termo: Texto a ser procurado (busca parcial, case-insensitive).
        limite: Número máximo de resultados por tipo de entidade e também o
            tamanho máximo da lista agregada devolvida ao cliente.
        usuario: Usuário autenticado que executa a busca (define permissões).

    Returns:
        Um ``RespostaBusca`` com o termo, o total de itens efetivamente
        retornados (ou seja, já após o limite global) e a lista de resultados.

    Raises:
        Nenhuma exceção de negócio; erros de banco são propagados.
    """
    # Padrão usado com ilike: casa o termo em qualquer posição do texto.
    padrao = f"%{termo}%"
    resultados: list[ResultadoBusca] = []

    # --- Arquivos: pesquisa apenas no título. ---
    for arquivo in (
        db.query(Arquivo).filter(Arquivo.titulo.ilike(padrao)).limit(limite).all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="arquivo",
                id=arquivo.id,
                titulo=arquivo.titulo,
                descricao=arquivo.categoria,
                extra=arquivo.tipo_mime,
            )
        )

    # --- Links: pesquisa no título OU na descrição. ---
    for link in (
        db.query(Link)
        .filter(Link.titulo.ilike(padrao) | Link.descricao.ilike(padrao))
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="link",
                id=link.id,
                titulo=link.titulo,
                descricao=link.descricao,
                extra=str(link.url),
            )
        )

    # --- Itens de backlog: título OU descrição. ---
    for item in (
        db.query(ItemBacklog)
        .filter(ItemBacklog.titulo.ilike(padrao) | ItemBacklog.descricao.ilike(padrao))
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="backlog",
                id=item.id,
                titulo=item.titulo,
                descricao=item.descricao,
                extra=item.status,
            )
        )

    # --- Reuniões: título OU descrição. ---
    for reuniao in (
        db.query(Reuniao)
        .filter(Reuniao.titulo.ilike(padrao) | Reuniao.descricao.ilike(padrao))
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="reuniao",
                id=reuniao.id,
                titulo=reuniao.titulo,
                descricao=reuniao.descricao,
                # Serializa o datetime para string no formato ISO 8601.
                extra=reuniao.data_hora_inicio.isoformat(),
            )
        )

    # --- Notebooks: título, subtítulo, conteúdo OU tags. ---
    for notebook in (
        db.query(Notebook)
        .filter(
            Notebook.titulo.ilike(padrao)
            | Notebook.subtitulo.ilike(padrao)
            | Notebook.conteudo.ilike(padrao)
            | Notebook.tags.ilike(padrao)
        )
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="notebook",
                id=notebook.id,
                titulo=notebook.titulo,
                descricao=notebook.subtitulo,
                extra=notebook.grupo,
            )
        )

    # --- Tarefas pessoais: sempre restritas ao usuário autenticado. ---
    for tarefa in (
        db.query(TarefaPessoal)
        .filter(
            TarefaPessoal.usuario_id == usuario.id,
            TarefaPessoal.titulo.ilike(padrao) | TarefaPessoal.descricao.ilike(padrao),
        )
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="tarefa",
                id=tarefa.id,
                titulo=tarefa.titulo,
                descricao=tarefa.descricao,
                extra=tarefa.status,
            )
        )

    # --- Notificações: escopo restrito ao usuário autenticado. ---
    # Mensagens privadas não podem vazar para outros usuários, por isso o
    # filtro por usuario_id vem junto com o filtro de texto na mesma query.
    # O tipo é devolvido em ``extra`` para o frontend escolher o ícone.
    for notificacao in (
        db.query(Notificacao)
        .filter(
            Notificacao.usuario_id == usuario.id,
            Notificacao.titulo.ilike(padrao) | Notificacao.mensagem.ilike(padrao),
        )
        .order_by(Notificacao.id)
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="notificacao",
                id=notificacao.id,
                titulo=notificacao.titulo,
                descricao=notificacao.mensagem,
                extra=notificacao.tipo,
            )
        )

    # --- Categorias: estrutura compartilhada, visível a todos os perfis. ---
    # Consulta direta nas colunas da categoria; não carregamos ``arquivos``
    # nem qualquer outro relacionamento, evitando consultas N+1.
    for categoria in (
        db.query(Categoria)
        .filter(
            Categoria.nome.ilike(padrao) | Categoria.descricao.ilike(padrao)
        )
        .order_by(Categoria.id)
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="categoria",
                id=categoria.id,
                titulo=categoria.nome,
                descricao=categoria.descricao,
            )
        )

    # --- Pastas: também compartilhadas; ``pasta_pai_id`` vira metadado. ---
    # A coluna ``pasta_pai_id`` é lida diretamente do registro consultado;
    # não é preciso buscar a pasta pai (que poderia gerar N+1).
    for pasta in (
        db.query(Pasta)
        .filter(Pasta.nome.ilike(padrao) | Pasta.descricao.ilike(padrao))
        .order_by(Pasta.id)
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="pasta",
                id=pasta.id,
                titulo=pasta.nome,
                descricao=pasta.descricao,
                extra="raiz" if pasta.pasta_pai_id is None else f"pai:{pasta.pasta_pai_id}",
            )
        )

    # --- Setores: estrutura organizacional compartilhada. ---
    # O status do setor é exposto em ``extra``; novamente, apenas colunas da
    # própria tabela são acessadas (sem carregar usuários/backlog).
    for setor in (
        db.query(Setor)
        .filter(Setor.nome.ilike(padrao) | Setor.descricao.ilike(padrao))
        .order_by(Setor.id)
        .limit(limite)
        .all()
    ):
        resultados.append(
            ResultadoBusca(
                tipo="setor",
                id=setor.id,
                titulo=setor.nome,
                descricao=setor.descricao,
                extra=setor.status,
            )
        )

    # --- Dados sensíveis: somente administradores podem buscar. ---
    if usuario.perfil == "ADMIN":
        # Mensalidades: pesquisa pelo nome do cliente.
        for mensalidade in (
            db.query(MensalidadeCliente)
            .filter(MensalidadeCliente.nome_cliente.ilike(padrao))
            .limit(limite)
            .all()
        ):
            resultados.append(
                ResultadoBusca(
                    tipo="mensalidade",
                    id=mensalidade.id,
                    titulo=mensalidade.nome_cliente,
                    descricao=mensalidade.observacao,
                    extra=mensalidade.status_pagamento,
                )
            )

        # Colaboradores: pesquisa por nome completo OU e-mail.
        # Clientes enxergam apenas usuários da própria empresa.
        consulta_usuarios = db.query(Usuario).filter(
            Usuario.nome_completo.ilike(padrao) | Usuario.email.ilike(padrao)
        )
        if (usuario.tipo_acesso or "FOCUS") != "FOCUS":
            consulta_usuarios = consulta_usuarios.filter(
                Usuario.empresa_id == usuario.empresa_id
            )
        for colaborador in consulta_usuarios.limit(limite).all():
            resultados.append(
                ResultadoBusca(
                    tipo="usuario",
                    id=colaborador.id,
                    titulo=colaborador.nome_completo,
                    descricao=colaborador.email,
                    extra=colaborador.perfil,
                )
            )

    # Aplica o limite global sobre a lista agregada de todos os módulos. O
    # recorte acontece antes de calcular ``total`` para que ele represente a
    # quantidade de resultados efetivamente devolvidos ao cliente (antes,
    # ``total`` contava tudo e ficava diferente de ``len(resultados)``).
    resultados = resultados[:limite]
    return RespostaBusca(termo=termo, total=len(resultados), resultados=resultados)
