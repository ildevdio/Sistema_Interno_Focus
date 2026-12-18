"""Isolamento multiempresa (multi-tenant) na camada de sessao.

Define o mixin ``EmpresaTenantMixin`` usado pelos modelos de dados e dois
listeners do SQLAlchemy:

- ``do_orm_execute``: adiciona automaticamente ``empresa_id = <empresa atual>``
  a toda consulta SELECT de entidades isoladas (inclusive ``db.get`` e
  carregamento de relacionamentos);
- ``before_flush``: preenche ``empresa_id`` em novos registros com a empresa
  da requisicao.

A empresa atual e guardada em ``Session.info`` pelo ``get_current_user``
(``app.core.deps``). Sem empresa definida na sessao (login, bootstrap,
migracoes) nenhum filtro e aplicado.
"""

from sqlalchemy import Column, Integer, Select, event
from sqlalchemy.orm import Session, with_loader_criteria

# Chave usada em ``Session.info`` para guardar a empresa da requisicao.
CHAVE_EMPRESA = "empresa_id"


class EmpresaTenantMixin:
    """Adiciona a coluna ``empresa_id`` (indexada) as tabelas isoladas.

    Toda entidade que herda este mixin passa a ser filtrada automaticamente
    pela empresa do usuario autenticado.
    """

    empresa_id = Column(Integer, nullable=True, index=True)


def definir_empresa(db: Session, empresa_id: int | None) -> None:
    """Define a empresa atual da sessao (usada pelo filtro automatico)."""
    db.info[CHAVE_EMPRESA] = empresa_id


def empresa_atual(db: Session) -> int | None:
    """Retorna a empresa atual da sessao, se houver."""
    return db.info.get(CHAVE_EMPRESA)


@event.listens_for(Session, "do_orm_execute")
def _aplicar_escopo_empresa(execute_state) -> None:
    """Acrescenta o filtro por empresa em toda consulta ORM de leitura."""
    if not execute_state.is_select:
        return

    empresa_id = execute_state.session.info.get(CHAVE_EMPRESA)
    if empresa_id is None:
        return

    # Apenas comandos SELECT do ORM (text() e outros statements ficam de fora).
    statement = execute_state.statement
    if not isinstance(statement, Select):
        return

    execute_state.statement = statement.options(
        with_loader_criteria(
            EmpresaTenantMixin,
            lambda cls: cls.empresa_id == empresa_id,
            include_aliases=True,
        )
    )


@event.listens_for(Session, "before_flush")
def _preencher_empresa(session, flush_context, instances) -> None:
    """Preenche ``empresa_id`` em novos registros isolados por empresa."""
    empresa_id = session.info.get(CHAVE_EMPRESA)
    if empresa_id is None:
        return

    for obj in session.new:
        if isinstance(obj, EmpresaTenantMixin) and getattr(obj, "empresa_id", None) is None:
            obj.empresa_id = empresa_id
