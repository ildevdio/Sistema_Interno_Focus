import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type {
  BacklogCampoConfig,
  BacklogEtapaConfig,
  BacklogItem,
  BacklogPayload,
  BacklogSessao,
  BacklogTipoConfig,
  PrioridadeBacklog,
  Setor,
  Usuario,
} from '../api/types'
import Modal from './Modal'
import ConfirmModal from './ConfirmModal'
import Skeleton from './Skeleton'
import {
  IconAlert,
  IconChevronRight,
  IconPlus,
  IconTag,
  IconTrash,
  IconUsers,
} from './icons'

interface BacklogsProps {
  /** Usuário autenticado, usado para ações de edição/exclusão. */
  usuario: Usuario
}

// Fallbacks históricos usados quando a empresa ainda não configurou nada.
const TIPOS_PADRAO = ['FEATURE', 'BUG', 'MELHORIA', 'INFRA', 'OUTRO']
const ETAPAS_PADRAO = ['PENDENTE', 'EM_ANDAMENTO', 'CONCLUIDO']
const ROTULOS_ETAPA: Record<string, string> = {
  PENDENTE: 'PENDENTE',
  EM_ANDAMENTO: 'EM ANDAMENTO',
  CONCLUIDO: 'CONCLUÍDO',
}
const CORES_ETAPA = ['amber', 'blue', 'green', 'violet', 'red']
const prioridades: PrioridadeBacklog[] = ['ALTA', 'MEDIA', 'BAIXA']

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/** Rótulo amigável de um tipo de item. */
function rotuloTipo(tipo: string): string {
  return tipo.charAt(0) + tipo.slice(1).toLowerCase()
}

/** Rótulo amigável de uma etapa. */
function rotuloEtapa(etapa: string): string {
  return ROTULOS_ETAPA[etapa] ?? etapa.replaceAll('_', ' ')
}

/** Rótulo amigável da prioridade. */
function rotuloPrioridade(prioridade: PrioridadeBacklog): string {
  return prioridade === 'MEDIA' ? 'MÉDIA' : prioridade
}

/** Classe de cor da prioridade. */
function classePrioridade(prioridade: PrioridadeBacklog): string {
  if (prioridade === 'ALTA') return 'red'
  if (prioridade === 'MEDIA') return 'amber'
  return 'green'
}

export default function Backlogs({ usuario }: BacklogsProps) {
  const [itens, setItens] = useState<BacklogItem[]>([])
  const [setores, setSetores] = useState<Setor[]>([])
  const [sessoes, setSessoes] = useState<BacklogSessao[]>([])
  const [configTipos, setConfigTipos] = useState<BacklogTipoConfig[]>([])
  const [configEtapas, setConfigEtapas] = useState<BacklogEtapaConfig[]>([])
  const [configCampos, setConfigCampos] = useState<BacklogCampoConfig[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  // Aba selecionada: null = "Geral" (itens sem sessão).
  const [sessaoAtiva, setSessaoAtiva] = useState<number | null>(null)

  // Filtros
  const [filtroTipo, setFiltroTipo] = useState<string>('TODOS')
  const [filtroPrioridade, setFiltroPrioridade] = useState<PrioridadeBacklog | 'TODAS'>(
    'TODAS',
  )
  const [buscaInput, setBuscaInput] = useState('')
  const [busca, setBusca] = useState('')

  // Arrastar e soltar entre colunas
  const [arrastando, setArrastando] = useState<BacklogItem | null>(null)

  // Formulário de criação/edição
  const [modalItem, setModalItem] = useState(false)
  const [editando, setEditando] = useState<BacklogItem | null>(null)
  const [titulo, setTitulo] = useState('')
  const [descricao, setDescricao] = useState('')
  const [tipo, setTipo] = useState('FEATURE')
  const [prioridade, setPrioridade] = useState<PrioridadeBacklog>('MEDIA')
  const [status, setStatus] = useState('PENDENTE')
  const [setorId, setSetorId] = useState('')
  const [sessaoId, setSessaoId] = useState('')
  const [camposExtras, setCamposExtras] = useState<Record<string, string | boolean>>({})
  const [salvando, setSalvando] = useState(false)
  const [erroFormulario, setErroFormulario] = useState<string | null>(null)

  // Sessões (criar/excluir)
  const [modalSessao, setModalSessao] = useState(false)
  const [nomeSessao, setNomeSessao] = useState('')
  const [descricaoSessao, setDescricaoSessao] = useState('')
  const [salvandoSessao, setSalvandoSessao] = useState(false)
  const [erroSessao, setErroSessao] = useState<string | null>(null)
  const [sessaoExcluindo, setSessaoExcluindo] = useState<BacklogSessao | null>(null)

  // Confirmação de exclusão de item (substitui o window.confirm)
  const [itemExcluindo, setItemExcluindo] = useState<BacklogItem | null>(null)

  // Paginação (skip/limit)
  const LIMITE = 10
  const [pagina, setPagina] = useState(1)
  const [total, setTotal] = useState(0)

  const ehAdmin = usuario.perfil === 'ADMIN'

  // Carrega itens (da sessão ativa), setores e a configuração. Os filtros de
  // tipo/prioridade/busca são aplicados localmente para manter as colunas do
  // kanban sempre sincronizadas.
  useEffect(() => {
    let ativo = true

    async function carregar() {
      setCarregando(true)
      setErro(null)

      try {
        const [paginaItens, paginaSetores, listaTipos, listaEtapas, listaCampos, listaSessoes] =
          await Promise.all([
            api.backlog.list({
              skip: (pagina - 1) * LIMITE,
              limit: LIMITE,
              ...(sessaoAtiva === null ? { sem_sessao: true } : { sessao_id: sessaoAtiva }),
            }),
            api.setores.list({ limit: 200 }),
            api.backlogConfig.tipos.list(),
            api.backlogConfig.etapas.list(),
            api.backlogConfig.campos.list(),
            api.backlogConfig.sessoes.list(),
          ])

        if (ativo) {
          setItens(paginaItens.items)
          setTotal(paginaItens.total)
          setSetores(paginaSetores.items)
          setConfigTipos(listaTipos)
          setConfigEtapas(listaEtapas)
          setConfigCampos(listaCampos)
          setSessoes(listaSessoes)
        }
      } catch (falha) {
        if (ativo) {
          setErro(mensagemDeErro(falha, 'Não foi possível carregar as Sessões.'))
        }
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    void carregar()
    return () => {
      ativo = false
    }
  }, [versao, pagina, sessaoAtiva])

  // ---- Valores derivados da configuração ----

  const tiposDisponiveis = useMemo(
    () =>
      configTipos.length > 0
        ? configTipos.filter((item) => item.ativo).map((item) => item.nome)
        : TIPOS_PADRAO,
    [configTipos],
  )

  const etapasDisponiveis = useMemo(
    () =>
      configEtapas.length > 0
        ? configEtapas.filter((item) => item.ativo).map((item) => item.nome)
        : ETAPAS_PADRAO,
    [configEtapas],
  )

  // Colunas = etapas configuradas + status existentes fora da configuração
  // (para itens antigos não "sumirem" do kanban).
  const colunas = useMemo(() => {
    const nomes = [...etapasDisponiveis]
    itens.forEach((item) => {
      if (!nomes.includes(item.status)) nomes.push(item.status)
    })
    return nomes.map((nome, indice) => ({
      id: nome,
      rotulo: rotuloEtapa(nome),
      dot:
        configEtapas.find((etapa) => etapa.nome === nome)?.cor ||
        CORES_ETAPA[indice % CORES_ETAPA.length],
    }))
  }, [configEtapas, etapasDisponiveis, itens])

  const itensFiltrados = itens.filter((item) => {
    const combinaTipo = filtroTipo === 'TODOS' || item.tipo === filtroTipo
    const combinaPrioridade =
      filtroPrioridade === 'TODAS' || item.prioridade === filtroPrioridade
    const termo = busca.toLowerCase()
    const combinaBusca =
      !termo ||
      item.titulo.toLowerCase().includes(termo) ||
      (item.descricao ?? '').toLowerCase().includes(termo)

    return combinaTipo && combinaPrioridade && combinaBusca
  })

  // Com filtro local ativo, a paginação do servidor não corresponde ao que o
  // kanban mostra: o rodapé passa a reportar a lista filtrada.
  const filtroAtivo =
    filtroTipo !== 'TODOS' || filtroPrioridade !== 'TODAS' || busca.length > 0

  const sessaoSelecionada = sessoes.find((sessao) => sessao.id === sessaoAtiva) ?? null

  // ---- Handlers ----

  /** Aplica a busca digitada. */
  function submeterBusca(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setBusca(buscaInput.trim())
  }

  /** Verifica se o usuário pode editar/excluir um item. */
  function podeGerenciar(item: BacklogItem): boolean {
    return ehAdmin || item.autor_id === usuario.id
  }

  /** Retorna o nome do setor a partir do id. */
  function nomeSetor(id: number | null): string {
    if (!id) return 'Sem setor'
    return setores.find((setor) => setor.id === id)?.nome ?? `Setor #${id}`
  }

  /** Troca a aba selecionada e volta à primeira página. */
  function trocarSessao(sessaoId: number | null) {
    setSessaoAtiva(sessaoId)
    setPagina(1)
  }

  /** Atualiza o valor de um campo extra do formulário. */
  function alterarCampoExtra(campoId: number, valor: string | boolean) {
    setCamposExtras((atual) => ({ ...atual, [campoId]: valor }))
  }

  /** Abre o formulário para um novo item. */
  function abrirNovo() {
    setEditando(null)
    setTitulo('')
    setDescricao('')
    setTipo(tiposDisponiveis[0] ?? 'OUTRO')
    setPrioridade('MEDIA')
    setStatus(etapasDisponiveis[0] ?? 'PENDENTE')
    setSetorId('')
    setSessaoId(sessaoAtiva === null ? '' : String(sessaoAtiva))
    setCamposExtras({})
    setErroFormulario(null)
    setModalItem(true)
  }

  /** Abre o formulário preenchido para edição. */
  function abrirEdicao(item: BacklogItem) {
    if (!podeGerenciar(item)) return

    setEditando(item)
    setTitulo(item.titulo)
    setDescricao(item.descricao ?? '')
    setTipo(item.tipo)
    setPrioridade(item.prioridade)
    setStatus(item.status)
    setSetorId(item.setor_id ? String(item.setor_id) : '')
    setSessaoId(item.sessao_id ? String(item.sessao_id) : '')
    setCamposExtras(
      Object.fromEntries(
        Object.entries(item.campos_extras ?? {}).map(([chave, valor]) => [
          chave,
          typeof valor === 'boolean' ? valor : String(valor ?? ''),
        ]),
      ),
    )
    setErroFormulario(null)
    setModalItem(true)
  }

  /** Cria ou atualiza o item do backlog. */
  async function salvarItem(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const tituloLimpo = titulo.trim()

    if (!tituloLimpo) {
      setErroFormulario('Informe o título do item.')
      return
    }

    // Monta os campos extras convertendo pelo tipo configurado e checando
    // os obrigatórios.
    const extras: Record<string, unknown> = {}
    for (const campo of configCampos.filter((item) => item.ativo)) {
      const valor = camposExtras[campo.id]
      const vazio =
        valor === undefined || valor === '' || valor === false
      if (vazio) {
        if (campo.obrigatorio) {
          setErroFormulario(`Preencha o campo obrigatório: ${campo.nome}`)
          return
        }
        continue
      }
      if (campo.tipo_campo === 'NUMERO') {
        extras[campo.id] = Number(valor)
      } else if (campo.tipo_campo === 'CHECKBOX') {
        extras[campo.id] = Boolean(valor)
      } else {
        extras[campo.id] = valor
      }
    }

    const payload: BacklogPayload = {
      titulo: tituloLimpo,
      descricao: descricao.trim() || null,
      tipo,
      prioridade,
      status,
      setor_id: setorId ? Number(setorId) : null,
      sessao_id: sessaoId ? Number(sessaoId) : null,
      campos_extras: Object.keys(extras).length > 0 ? extras : null,
    }

    setSalvando(true)
    setErroFormulario(null)

    try {
      if (editando) {
        await api.backlog.update(editando.id, payload)
      } else {
        await api.backlog.create(payload)
      }

      setModalItem(false)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErroFormulario(mensagemDeErro(falha, 'Não foi possível salvar o item.'))
    } finally {
      setSalvando(false)
    }
  }

  /** Move um item para outra coluna. */
  async function mudarStatus(item: BacklogItem, novoStatus: string) {
    if (item.status === novoStatus || !podeGerenciar(item)) return

    try {
      await api.backlog.status(item.id, novoStatus)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível mover o item.'))
    }
  }

  /** Abre a confirmação de exclusão de um item. */
  function excluirItem(item: BacklogItem) {
    setItemExcluindo(item)
  }

  /** Executa a exclusão confirmada do item. */
  async function confirmarExclusaoItem() {
    if (!itemExcluindo) return

    try {
      await api.backlog.remove(itemExcluindo.id)
      setItemExcluindo(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível excluir o item.'))
      setItemExcluindo(null)
    }
  }

  /** Cria uma nova sessão kanban (aba). */
  async function criarSessao(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = nomeSessao.trim()
    if (!nomeLimpo) {
      setErroSessao('Informe o nome da sessão.')
      return
    }

    setSalvandoSessao(true)
    setErroSessao(null)
    try {
      const criada = await api.backlogConfig.sessoes.create({
        nome: nomeLimpo,
        descricao: descricaoSessao.trim() || null,
      })
      setModalSessao(false)
      setNomeSessao('')
      setDescricaoSessao('')
      setVersao((valor) => valor + 1)
      trocarSessao(criada.id)
    } catch (falha) {
      setErroSessao(mensagemDeErro(falha, 'Não foi possível criar a sessão.'))
    } finally {
      setSalvandoSessao(false)
    }
  }

  /** Executa a exclusão confirmada de uma sessão. */
  async function confirmarExclusaoSessao() {
    if (!sessaoExcluindo) return
    try {
      await api.backlogConfig.sessoes.remove(sessaoExcluindo.id)
      setSessaoExcluindo(null)
      if (sessaoAtiva === sessaoExcluindo.id) trocarSessao(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível excluir a sessão.'))
      setSessaoExcluindo(null)
    }
  }

  return (
    <div className="page backlogs">
      {/* Abas de sessões: cada sessão é uma aba; "Geral" agrupa itens sem sessão. */}
      <div className="sessoes-tabs" role="tablist" aria-label="Sessões do kanban">
        <button
          type="button"
          role="tab"
          aria-selected={sessaoAtiva === null}
          className={`sessao-tab${sessaoAtiva === null ? ' active' : ''}`}
          onClick={() => trocarSessao(null)}
        >
          Geral
        </button>
        {sessoes.map((sessao) => (
          <button
            key={sessao.id}
            type="button"
            role="tab"
            aria-selected={sessaoAtiva === sessao.id}
            className={`sessao-tab${sessaoAtiva === sessao.id ? ' active' : ''}`}
            onClick={() => trocarSessao(sessao.id)}
            title={sessao.descricao ?? sessao.nome}
          >
            {sessao.nome}
            <span className="sessao-contagem">{sessao.total_itens}</span>
          </button>
        ))}
        <button
          type="button"
          className="sessao-tab nova"
          title="Nova sessão"
          aria-label="Nova sessão"
          onClick={() => {
            setErroSessao(null)
            setModalSessao(true)
          }}
        >
          <IconPlus size={14} />
        </button>
        {sessaoSelecionada && ehAdmin && (
          <button
            type="button"
            className="sessao-tab excluir"
            title="Excluir sessão"
            aria-label="Excluir sessão"
            onClick={() => setSessaoExcluindo(sessaoSelecionada)}
          >
            <IconTrash size={13} />
          </button>
        )}
      </div>

      <div className="backlog-head">
        <div className="backlog-filters">
          <button
            className={`filter${filtroTipo === 'TODOS' ? ' active' : ''}`}
            onClick={() => setFiltroTipo('TODOS')}
          >
            Todos
          </button>
          {tiposDisponiveis.map((opcao) => (
            <button
              key={opcao}
              className={`filter${filtroTipo === opcao ? ' active' : ''}`}
              onClick={() => setFiltroTipo(opcao)}
            >
              {rotuloTipo(opcao)}
            </button>
          ))}
        </div>

        <div className="backlog-actions">
          <form className="search-bar sm" onSubmit={submeterBusca}>
            <IconTag size={15} />
            <input
              type="search"
              placeholder="Buscar nas Sessões"
              value={buscaInput}
              onChange={(evento) => setBuscaInput(evento.target.value)}
              aria-label="Buscar nas Sessões"
            />
          </form>

          <select
            className="filter-select"
            value={filtroPrioridade}
            onChange={(evento) =>
              setFiltroPrioridade(evento.target.value as PrioridadeBacklog | 'TODAS')
            }
            aria-label="Filtrar por prioridade"
          >
            <option value="TODAS">Todas as prioridades</option>
            {prioridades.map((opcao) => (
              <option key={opcao} value={opcao}>
                {rotuloPrioridade(opcao)}
              </option>
            ))}
          </select>

          <button className="btn-primary" onClick={abrirNovo}>
            <IconPlus size={16} /> Novo item
          </button>
        </div>
      </div>

      {erro && <div className="form-error">{erro}</div>}

      <div className="kanban">
        {colunas.map((coluna) => {
          const itensDaColuna = itensFiltrados.filter((item) => item.status === coluna.id)

          return (
            <section
              className="kanban-col"
              key={coluna.id}
              onDragOver={(evento) => {
                if (arrastando && podeGerenciar(arrastando)) evento.preventDefault()
              }}
              onDrop={() => {
                if (arrastando && podeGerenciar(arrastando)) {
                  void mudarStatus(arrastando, coluna.id)
                }
                setArrastando(null)
              }}
            >
              <div className="kanban-head">
                <span className={`kanban-dot dot-${coluna.dot}`} />
                <strong>{coluna.rotulo}</strong>
                <b>{itensDaColuna.length}</b>
              </div>

              <div className="kanban-cards">
                {carregando && (
                  <div className="skeleton-list" aria-hidden="true">
                    {Array.from({ length: 3 }, (_, indice) => (
                      <Skeleton key={indice} largura="longa" />
                    ))}
                  </div>
                )}

                {!carregando &&
                  itensDaColuna.map((item) => {
                    const gerenciavel = podeGerenciar(item)
                    return (
                      <article
                        className={`kanban-card${arrastando?.id === item.id ? ' dragging' : ''}`}
                        key={item.id}
                        draggable={gerenciavel}
                        onDragStart={() => {
                          if (gerenciavel) setArrastando(item)
                        }}
                        onDragEnd={() => setArrastando(null)}
                      >
                        <div className="kanban-card-top">
                          <span className="chip">
                            <IconTag size={12} /> {rotuloTipo(item.tipo)}
                          </span>
                          <span className={`chip prio-${classePrioridade(item.prioridade)}`}>
                            {rotuloPrioridade(item.prioridade)}
                          </span>
                        </div>

                        <h4
                          className="kanban-card-title"
                          onClick={() => abrirEdicao(item)}
                          title={gerenciavel ? 'Editar item' : item.titulo}
                        >
                          {item.titulo}
                        </h4>
                        <p>{item.descricao || 'Sem descrição.'}</p>

                        {sessaoAtiva === null && item.sessao_id && (
                          <span className="chip sessao-chip">
                            {sessoes.find((sessao) => sessao.id === item.sessao_id)?.nome ??
                              `Sessão #${item.sessao_id}`}
                          </span>
                        )}

                        <div className="kanban-card-foot">
                          <span>
                            <IconUsers size={13} />{' '}
                            {item.autor_id === usuario.id ? 'Você' : `Usuário #${item.autor_id}`}
                          </span>
                          <span className="muted">{nomeSetor(item.setor_id)}</span>
                        </div>

                        <div className="kanban-card-actions">
                          <select
                            className="kanban-status"
                            value={item.status}
                            disabled={!gerenciavel}
                            onChange={(evento) => void mudarStatus(item, evento.target.value)}
                            aria-label="Mover item de etapa"
                          >
                            {colunas.map((opcao) => (
                              <option key={opcao.id} value={opcao.id}>
                                {opcao.rotulo}
                              </option>
                            ))}
                          </select>

                          {gerenciavel && (
                            <button
                              className="icon-btn sm danger"
                              title="Excluir item"
                              onClick={() => excluirItem(item)}
                            >
                              <IconTrash size={14} />
                            </button>
                          )}
                        </div>
                      </article>
                    )
                  })}

                {!carregando && itensDaColuna.length === 0 && (
                  <div className="empty-inline">Nenhum item nesta coluna.</div>
                )}
              </div>
            </section>
          )
        })}
      </div>

      <div className="pagination">
        <button
          className="btn-ghost sm"
          disabled={pagina === 1 || carregando}
          onClick={() => setPagina((atual) => atual - 1)}
        >
          <IconChevronRight size={14} style={{ transform: 'rotate(180deg)' }} />
          Anterior
        </button>
        <span>
          {carregando
            ? 'Carregando...'
            : filtroAtivo
              ? `Exibindo ${itensFiltrados.length} de ${itens.length} item(ns) desta página (filtros ativos)`
              : `Exibindo ${itens.length > 0 ? (pagina - 1) * LIMITE + 1 : 0} a ${Math.min(
                  pagina * LIMITE,
                  total,
                )} de ${total} item(ns)`}
        </span>
        <button
          className="btn-ghost sm"
          disabled={pagina * LIMITE >= total || carregando}
          onClick={() => setPagina((atual) => atual + 1)}
        >
          Próximo
          <IconChevronRight size={14} />
        </button>
      </div>

      <div className="backlog-foot muted">
        <IconAlert size={15} /> Arraste os cartões entre as colunas ou use o seletor de
        etapa. Cada aba é uma sessão kanban independente.
      </div>

      {modalItem && (
        <Modal
          titulo={editando ? 'Editar item' : 'Novo item'}
          onClose={() => setModalItem(false)}
        >
          <form className="form-grid" onSubmit={salvarItem}>
            <label className="field">
              <span>Título</span>
              <input
                type="text"
                value={titulo}
                onChange={(evento) => setTitulo(evento.target.value)}
                placeholder="Ex.: Corrigir timeout no login"
              />
            </label>

            <label className="field">
              <span>Descrição</span>
              <textarea
                rows={3}
                value={descricao}
                onChange={(evento) => setDescricao(evento.target.value)}
                placeholder="Contexto, critérios de aceite, links..."
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Tipo</span>
                <select value={tipo} onChange={(evento) => setTipo(evento.target.value)}>
                  {tiposDisponiveis.map((opcao) => (
                    <option key={opcao} value={opcao}>
                      {rotuloTipo(opcao)}
                    </option>
                  ))}
                </select>
              </label>

              <label className="field">
                <span>Prioridade</span>
                <select
                  value={prioridade}
                  onChange={(evento) =>
                    setPrioridade(evento.target.value as PrioridadeBacklog)
                  }
                >
                  {prioridades.map((opcao) => (
                    <option key={opcao} value={opcao}>
                      {rotuloPrioridade(opcao)}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="form-row">
              <label className="field">
                <span>Etapa</span>
                <select
                  value={status}
                  onChange={(evento) => setStatus(evento.target.value)}
                >
                  {colunas.map((opcao) => (
                    <option key={opcao.id} value={opcao.id}>
                      {opcao.rotulo}
                    </option>
                  ))}
                </select>
              </label>

              <label className="field">
                <span>Setor</span>
                <select
                  value={setorId}
                  onChange={(evento) => setSetorId(evento.target.value)}
                >
                  <option value="">Sem setor</option>
                  {setores.map((setor) => (
                    <option key={setor.id} value={setor.id}>
                      {setor.nome}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <label className="field">
              <span>Sessão</span>
              <select
                value={sessaoId}
                onChange={(evento) => setSessaoId(evento.target.value)}
              >
                <option value="">Geral (sem sessão)</option>
                {sessoes.map((sessao) => (
                  <option key={sessao.id} value={sessao.id}>
                    {sessao.nome}
                  </option>
                ))}
              </select>
            </label>

            {/* Campos extras definidos na configuração da empresa. */}
            {configCampos.filter((campo) => campo.ativo).length > 0 && (
              <div className="campos-extras">
                <span className="campos-extras-titulo">Campos personalizados</span>
                {configCampos
                  .filter((campo) => campo.ativo)
                  .map((campo) => (
                    <label className="field" key={campo.id}>
                      <span>
                        {campo.nome}
                        {campo.obrigatorio ? ' *' : ''}
                      </span>
                      {campo.tipo_campo === 'SELECAO' ? (
                        <select
                          value={String(camposExtras[campo.id] ?? '')}
                          onChange={(evento) =>
                            alterarCampoExtra(campo.id, evento.target.value)
                          }
                        >
                          <option value="">Selecione...</option>
                          {(campo.opcoes ?? []).map((opcao) => (
                            <option key={opcao} value={opcao}>
                              {opcao}
                            </option>
                          ))}
                        </select>
                      ) : campo.tipo_campo === 'CHECKBOX' ? (
                        <input
                          type="checkbox"
                          checked={Boolean(camposExtras[campo.id])}
                          onChange={(evento) =>
                            alterarCampoExtra(campo.id, evento.target.checked)
                          }
                        />
                      ) : (
                        <input
                          type={
                            campo.tipo_campo === 'NUMERO'
                              ? 'number'
                              : campo.tipo_campo === 'DATA'
                                ? 'date'
                                : 'text'
                          }
                          value={String(camposExtras[campo.id] ?? '')}
                          onChange={(evento) =>
                            alterarCampoExtra(campo.id, evento.target.value)
                          }
                        />
                      )}
                    </label>
                  ))}
              </div>
            )}

            {erroFormulario && <div className="form-error">{erroFormulario}</div>}

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={() => setModalItem(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvando}>
                {salvando ? 'Salvando...' : editando ? 'Salvar alterações' : 'Criar item'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modalSessao && (
        <Modal titulo="Nova sessão" onClose={() => setModalSessao(false)}>
          <form className="form-grid" onSubmit={criarSessao}>
            <label className="field">
              <span>Nome da sessão</span>
              <input
                type="text"
                value={nomeSessao}
                onChange={(evento) => setNomeSessao(evento.target.value)}
                placeholder="Ex.: Sprint 12"
              />
            </label>
            <label className="field">
              <span>Descrição</span>
              <textarea
                rows={2}
                value={descricaoSessao}
                onChange={(evento) => setDescricaoSessao(evento.target.value)}
                placeholder="Opcional"
              />
            </label>

            {erroSessao && <div className="form-error">{erroSessao}</div>}

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={() => setModalSessao(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvandoSessao}>
                {salvandoSessao ? 'Criando...' : 'Criar sessão'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {itemExcluindo && (
        <ConfirmModal
          titulo="Excluir item"
          mensagem={`Tem certeza que deseja excluir o item "${itemExcluindo.titulo}"?`}
          tipo="exclusao"
          textoConfirmar="Excluir"
          onConfirmar={() => void confirmarExclusaoItem()}
          onCancelar={() => setItemExcluindo(null)}
        />
      )}

      {sessaoExcluindo && (
        <ConfirmModal
          titulo="Excluir sessão"
          mensagem={`Excluir a sessão "${sessaoExcluindo.nome}"? Os itens dela voltam para a aba "Geral".`}
          tipo="exclusao"
          textoConfirmar="Excluir"
          onConfirmar={() => void confirmarExclusaoSessao()}
          onCancelar={() => setSessaoExcluindo(null)}
        />
      )}
    </div>
  )
}


