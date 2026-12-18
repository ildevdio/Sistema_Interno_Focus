import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type {
  BacklogCampoConfig,
  BacklogEtapaConfig,
  BacklogTipoConfig,
  TipoCampoBacklog,
} from '../api/types'
import { IconPlus, IconTrash } from './icons'

interface ConfiguracaoBacklogProps {
  /** Indica se o usuário pode alterar a configuração (ADMIN). */
  ehAdmin: boolean
}

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

const TIPOS_CAMPO: { id: TipoCampoBacklog; rotulo: string }[] = [
  { id: 'TEXTO', rotulo: 'Texto' },
  { id: 'NUMERO', rotulo: 'Número' },
  { id: 'DATA', rotulo: 'Data' },
  { id: 'SELECAO', rotulo: 'Seleção' },
  { id: 'CHECKBOX', rotulo: 'Sim/Não' },
]

/**
 * Configuração da categoria Sessões: tipos de item, etapas do kanban e campos
 * extras do formulário. Leitura liberada a quem tem o módulo; escrita só ADMIN.
 */
export default function ConfiguracaoBacklog({ ehAdmin }: ConfiguracaoBacklogProps) {
  const [tipos, setTipos] = useState<BacklogTipoConfig[]>([])
  const [etapas, setEtapas] = useState<BacklogEtapaConfig[]>([])
  const [campos, setCampos] = useState<BacklogCampoConfig[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  // Formulários de criação
  const [novoTipo, setNovoTipo] = useState('')
  const [novaEtapa, setNovaEtapa] = useState('')
  const [novoCampo, setNovoCampo] = useState('')
  const [tipoCampo, setTipoCampo] = useState<TipoCampoBacklog>('TEXTO')
  const [opcoesCampo, setOpcoesCampo] = useState('')
  const [campoObrigatorio, setCampoObrigatorio] = useState(false)
  const [salvando, setSalvando] = useState(false)

  useEffect(() => {
    let ativo = true

    async function carregar() {
      setCarregando(true)
      setErro(null)
      try {
        const [listaTipos, listaEtapas, listaCampos] = await Promise.all([
          api.backlogConfig.tipos.list(),
          api.backlogConfig.etapas.list(),
          api.backlogConfig.campos.list(),
        ])
        if (ativo) {
          setTipos(listaTipos)
          setEtapas(listaEtapas)
          setCampos(listaCampos)
        }
      } catch (falha) {
        if (ativo) {
          setErro(mensagemDeErro(falha, 'Não foi possível carregar a configuração.'))
        }
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    void carregar()
    return () => {
      ativo = false
    }
  }, [versao])

  /** Executa uma alteração e recarrega a lista. */
  async function executar(acao: () => Promise<unknown>, padrao: string) {
    setSalvando(true)
    setErro(null)
    try {
      await acao()
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, padrao))
    } finally {
      setSalvando(false)
    }
  }

  /** Cria um tipo de item. */
  function criarTipo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nome = novoTipo.trim()
    if (!nome) return
    void executar(async () => {
      await api.backlogConfig.tipos.create({ nome })
      setNovoTipo('')
    }, 'Não foi possível criar o tipo.')
  }

  /** Cria uma etapa do kanban. */
  function criarEtapa(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nome = novaEtapa.trim()
    if (!nome) return
    void executar(async () => {
      await api.backlogConfig.etapas.create({ nome })
      setNovaEtapa('')
    }, 'Não foi possível criar a etapa.')
  }

  /** Cria um campo extra. */
  function criarCampo(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nome = novoCampo.trim()
    if (!nome) return
    void executar(async () => {
      await api.backlogConfig.campos.create({
        nome,
        tipo_campo: tipoCampo,
        opcoes:
          tipoCampo === 'SELECAO'
            ? opcoesCampo
                .split(',')
                .map((opcao) => opcao.trim())
                .filter(Boolean)
            : null,
        obrigatorio: campoObrigatorio,
      })
      setNovoCampo('')
      setOpcoesCampo('')
      setCampoObrigatorio(false)
      setTipoCampo('TEXTO')
    }, 'Não foi possível criar o campo.')
  }

  return (
    <div className="config-backlog">
      {erro && <div className="form-error">{erro}</div>}

      <div className="config-grid">
        <section className="panel config-card">
          <div className="panel-head">
            <h3>Tipos de item</h3>
            <span className="muted">{tipos.length} configurado(s)</span>
          </div>

          {ehAdmin && (
            <form className="config-form" onSubmit={criarTipo}>
              <input
                type="text"
                value={novoTipo}
                onChange={(evento) => setNovoTipo(evento.target.value)}
                placeholder="Ex.: SUPORTE"
                maxLength={60}
              />
              <button
                type="submit"
                className="icon-btn sm"
                title="Adicionar tipo"
                disabled={salvando}
              >
                <IconPlus size={14} />
              </button>
            </form>
          )}

          <div className="config-lista">
            {carregando && <div className="empty-inline">Carregando...</div>}
            {!carregando && tipos.length === 0 && (
              <div className="empty-inline">Nenhum tipo. Os padrões são usados.</div>
            )}
            {tipos.map((tipo) => (
              <div className="config-linha" key={tipo.id}>
                <span className="pill pill-violet">{tipo.nome}</span>
                {ehAdmin && (
                  <button
                    className="icon-btn sm danger"
                    title="Remover tipo"
                    onClick={() =>
                      void executar(
                        () => api.backlogConfig.tipos.remove(tipo.id),
                        'Não foi possível remover o tipo.',
                      )
                    }
                  >
                    <IconTrash size={13} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="panel config-card">
          <div className="panel-head">
            <h3>Etapas do kanban</h3>
            <span className="muted">{etapas.length} configurada(s)</span>
          </div>

          {ehAdmin && (
            <form className="config-form" onSubmit={criarEtapa}>
              <input
                type="text"
                value={novaEtapa}
                onChange={(evento) => setNovaEtapa(evento.target.value)}
                placeholder="Ex.: EM TESTE"
                maxLength={60}
              />
              <button
                type="submit"
                className="icon-btn sm"
                title="Adicionar etapa"
                disabled={salvando}
              >
                <IconPlus size={14} />
              </button>
            </form>
          )}

          <div className="config-lista">
            {carregando && <div className="empty-inline">Carregando...</div>}
            {!carregando && etapas.length === 0 && (
              <div className="empty-inline">Nenhuma etapa. Os padrões são usados.</div>
            )}
            {etapas.map((etapa, indice) => (
              <div className="config-linha" key={etapa.id}>
                <span className="config-ordem">{indice + 1}</span>
                <strong>{etapa.nome}</strong>
                {ehAdmin && (
                  <button
                    className="icon-btn sm danger"
                    title="Remover etapa"
                    onClick={() =>
                      void executar(
                        () => api.backlogConfig.etapas.remove(etapa.id),
                        'Não foi possível remover a etapa.',
                      )
                    }
                  >
                    <IconTrash size={13} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>

        <section className="panel config-card">
          <div className="panel-head">
            <h3>Campos do item</h3>
            <span className="muted">{campos.length} configurado(s)</span>
          </div>

          {ehAdmin && (
            <form className="config-form config-form-campo" onSubmit={criarCampo}>
              <input
                type="text"
                value={novoCampo}
                onChange={(evento) => setNovoCampo(evento.target.value)}
                placeholder="Nome do campo"
                maxLength={60}
              />
              <select
                value={tipoCampo}
                onChange={(evento) => setTipoCampo(evento.target.value as TipoCampoBacklog)}
                aria-label="Tipo do campo"
              >
                {TIPOS_CAMPO.map((opcao) => (
                  <option key={opcao.id} value={opcao.id}>
                    {opcao.rotulo}
                  </option>
                ))}
              </select>
              {tipoCampo === 'SELECAO' && (
                <input
                  type="text"
                  value={opcoesCampo}
                  onChange={(evento) => setOpcoesCampo(evento.target.value)}
                  placeholder="Opções separadas por vírgula"
                />
              )}
              <label className="check-linha">
                <input
                  type="checkbox"
                  checked={campoObrigatorio}
                  onChange={(evento) => setCampoObrigatorio(evento.target.checked)}
                />
                <span>Obrigatório</span>
              </label>
              <button
                type="submit"
                className="icon-btn sm"
                title="Adicionar campo"
                disabled={salvando}
              >
                <IconPlus size={14} />
              </button>
            </form>
          )}

          <div className="config-lista">
            {carregando && <div className="empty-inline">Carregando...</div>}
            {!carregando && campos.length === 0 && (
              <div className="empty-inline">Nenhum campo extra configurado.</div>
            )}
            {campos.map((campo) => (
              <div className="config-linha" key={campo.id}>
                <span className="pill">{campo.nome}</span>
                <span className="muted">
                  {campo.tipo_campo}
                  {campo.obrigatorio ? ' · obrigatório' : ''}
                  {campo.opcoes && campo.opcoes.length > 0
                    ? ` · ${campo.opcoes.join(', ')}`
                    : ''}
                </span>
                {ehAdmin && (
                  <button
                    className="icon-btn sm danger"
                    title="Remover campo"
                    onClick={() =>
                      void executar(
                        () => api.backlogConfig.campos.remove(campo.id),
                        'Não foi possível remover o campo.',
                      )
                    }
                  >
                    <IconTrash size={13} />
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  )
}
