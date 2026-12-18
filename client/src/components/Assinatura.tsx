import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type {
  Assinatura as AssinaturaTipo,
  AssinaturaAdminPayload,
  Empresa,
  Plano,
  Usuario,
} from '../api/types'
import PageHeader from './PageHeader'
import { IconCheck, IconRefresh } from './icons'

interface AssinaturaProps {
  usuario: Usuario
}

const STATUS_LABEL: Record<string, string> = {
  TRIAL: 'Trial',
  ATIVA: 'Ativa',
  PENDENTE: 'Pendente',
  VENCIDA: 'Vencida',
  SUSPENSA: 'Suspensa',
  CANCELADA: 'Cancelada',
}

/** Converte erros da API em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/** Formata bytes em MB/GB. */
function formatarBytes(bytes: number): string {
  if (bytes >= 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

/** Formata o preço mensal em reais. */
function formatarPreco(valor: number | string): string {
  const numero = Number(valor)
  if (!numero) return 'Sob consulta'
  return numero.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

/** Texto de um limite (0 = ilimitado). */
function textoLimite(valor: number, sufixo: string): string {
  return valor ? `${valor} ${sufixo}` : 'Ilimitado'
}

/** Variante visual do status da assinatura. */
function pillDoStatus(status: string): string {
  if (status === 'ATIVA') return 'green'
  if (status === 'TRIAL' || status === 'PENDENTE') return 'amber'
  return 'red'
}

export default function Assinatura({ usuario }: AssinaturaProps) {
  const [assinatura, setAssinatura] = useState<AssinaturaTipo | null>(null)
  const [planos, setPlanos] = useState<Plano[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [mensagem, setMensagem] = useState<string | null>(null)
  const [solicitando, setSolicitando] = useState<number | null>(null)

  const ehAdmin = usuario.perfil === 'ADMIN'
  const ehFocusAdmin = ehAdmin && usuario.tipo_acesso === 'FOCUS'

  // Gestão da assinatura de outras empresas (somente Focus ADMIN).
  const [empresas, setEmpresas] = useState<Empresa[]>([])
  const [empresaSel, setEmpresaSel] = useState('')
  const [adminAssinatura, setAdminAssinatura] = useState<AssinaturaTipo | null>(null)
  const [adminPlano, setAdminPlano] = useState('')
  const [adminStatus, setAdminStatus] = useState('TRIAL')
  const [adminTrialFim, setAdminTrialFim] = useState('')
  const [adminPeriodoFim, setAdminPeriodoFim] = useState('')
  const [salvandoAdmin, setSalvandoAdmin] = useState(false)

  async function carregar() {
    setCarregando(true)
    setErro(null)
    try {
      const [minha, catalogo] = await Promise.all([
        api.assinatura.minha(),
        // Focus ADMIN também enxerga o plano interno no gerenciador;
        // o catálogo de cards abaixo filtra os internos de qualquer forma.
        api.planos.list(ehFocusAdmin),
      ])
      setAssinatura(minha)
      setPlanos(catalogo)
      if (ehFocusAdmin) {
        const pagina = await api.empresas.list({ limit: 500 })
        setEmpresas(pagina.items)
      }
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível carregar a assinatura.'))
    } finally {
      setCarregando(false)
    }
  }

  useEffect(() => {
    // Carregamento inicial: o estado de loading é intencional aqui.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void carregar()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /** Solicita a contratação/upgrade de um plano. */
  async function assinar(planoId: number) {
    setSolicitando(planoId)
    setErro(null)
    setMensagem(null)
    try {
      const atualizada = await api.assinatura.assinar(planoId)
      setAssinatura(atualizada)
      setMensagem(
        'Solicitação registrada! O plano será ativado após a confirmação do pagamento.',
      )
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível solicitar o plano.'))
    } finally {
      setSolicitando(null)
    }
  }

  /** Carrega a assinatura da empresa selecionada (Focus ADMIN). */
  async function selecionarEmpresa(id: string) {
    setEmpresaSel(id)
    setAdminAssinatura(null)
    setErro(null)
    if (!id) return
    try {
      const alvo = await api.assinatura.daEmpresa(Number(id))
      setAdminAssinatura(alvo)
      setAdminPlano(String(alvo.plano.id))
      setAdminStatus(alvo.status)
      setAdminTrialFim(alvo.trial_fim ? alvo.trial_fim.slice(0, 10) : '')
      setAdminPeriodoFim(alvo.periodo_fim ? alvo.periodo_fim.slice(0, 10) : '')
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível carregar a empresa.'))
    }
  }

  /** Salva os ajustes manuais da assinatura (Focus ADMIN). */
  async function salvarAdmin(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!empresaSel) return
    setSalvandoAdmin(true)
    setErro(null)
    setMensagem(null)
    try {
      const payload: AssinaturaAdminPayload = {
        plano_id: Number(adminPlano),
        status: adminStatus as AssinaturaAdminPayload['status'],
        trial_fim: adminTrialFim
          ? new Date(`${adminTrialFim}T00:00:00`).toISOString()
          : null,
        periodo_fim: adminPeriodoFim
          ? new Date(`${adminPeriodoFim}T00:00:00`).toISOString()
          : null,
      }
      const atualizada = await api.assinatura.atualizar(Number(empresaSel), payload)
      setAdminAssinatura(atualizada)
      setMensagem('Assinatura atualizada.')
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível salvar a assinatura.'))
    } finally {
      setSalvandoAdmin(false)
    }
  }

  if (carregando) {
    return (
      <div className="page">
        <div className="muted" style={{ display: 'flex', gap: 10, alignItems: 'center', padding: 24 }}>
          <span className="spinner" /> Carregando assinatura...
        </div>
      </div>
    )
  }

  const percentualUsuarios =
    assinatura && assinatura.plano.max_usuarios
      ? Math.min(100, (assinatura.uso.usuarios / assinatura.plano.max_usuarios) * 100)
      : 0
  const limiteStorageBytes = (assinatura?.plano.max_storage_mb ?? 0) * 1024 * 1024
  const percentualStorage =
    assinatura && limiteStorageBytes
      ? Math.min(100, (assinatura.uso.storage_bytes / limiteStorageBytes) * 100)
      : 0

  return (
    <div className="page">
      <PageHeader
        title="Assinatura"
        subtitle="Plano, trial e limites do seu workspace."
        actions={
          <button type="button" className="btn-ghost" onClick={() => void carregar()}>
            <IconRefresh size={16} />
            <span>Atualizar</span>
          </button>
        }
      />

      {erro && <div className="form-error">{erro}</div>}
      {mensagem && <div className="form-success">{mensagem}</div>}

      {assinatura && (
        <>
          {assinatura.status_efetivo === 'TRIAL' && (
            <div className="card" style={{ marginBottom: 16 }}>
              <strong>
                {assinatura.dias_restantes_trial === 0
                  ? 'Seu trial termina hoje.'
                  : `Trial: ${assinatura.dias_restantes_trial} dia(s) restante(s).`}
              </strong>
              <p className="muted" style={{ marginTop: 6 }}>
                Aproveite todos os recursos. Depois do trial, escolha um plano para
                continuar criando usuários e enviando arquivos.
              </p>
            </div>
          )}

          {(assinatura.status_efetivo === 'VENCIDA' ||
            assinatura.status_efetivo === 'SUSPENSA' ||
            assinatura.status_efetivo === 'CANCELADA') && (
            <div className="card" style={{ marginBottom: 16, borderColor: 'var(--danger, #b42318)' }}>
              <strong>Trial encerrado ou assinatura inativa.</strong>
              <p className="muted" style={{ marginTop: 6 }}>
                Você continua acessando os dados, mas novas criações e uploads estão
                bloqueados até escolher um plano.
              </p>
            </div>
          )}

          <section className="panel" style={{ marginBottom: 16 }}>
            <div className="panel-head">
              <h3>Seu plano</h3>
              <span className={`pill pill-${pillDoStatus(assinatura.status_efetivo)}`}>
                {STATUS_LABEL[assinatura.status_efetivo] ?? assinatura.status_efetivo}
              </span>
            </div>

            <div style={{ padding: '16px 18px', display: 'grid', gap: 18 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
                <div>
                  <strong style={{ fontSize: 18 }}>{assinatura.plano.nome}</strong>
                  <p className="muted">{assinatura.plano.descricao}</p>
                </div>
                <span className="chip">{formatarPreco(assinatura.plano.preco_mensal)}/mês</span>
              </div>

              <div>
                <div className="muted" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <span>Usuários</span>
                  <span>
                    {assinatura.uso.usuarios} / {textoLimite(assinatura.plano.max_usuarios, '')}
                  </span>
                </div>
                <div style={{ height: 8, borderRadius: 8, background: 'var(--surface-2, rgba(127,127,127,.18))' }}>
                  <div style={{ width: `${percentualUsuarios}%`, height: 8, borderRadius: 8, background: 'var(--brand, #5500B2)' }} />
                </div>
              </div>

              <div>
                <div className="muted" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                  <span>Armazenamento</span>
                  <span>
                    {formatarBytes(assinatura.uso.storage_bytes)} /{' '}
                    {assinatura.plano.max_storage_mb
                      ? `${(assinatura.plano.max_storage_mb / 1024).toFixed(0)} GB`
                      : 'Ilimitado'}
                  </span>
                </div>
                <div style={{ height: 8, borderRadius: 8, background: 'var(--surface-2, rgba(127,127,127,.18))' }}>
                  <div style={{ width: `${percentualStorage}%`, height: 8, borderRadius: 8, background: 'var(--brand, #5500B2)' }} />
                </div>
              </div>
            </div>
          </section>

          <section className="panel">
            <div className="panel-head">
              <h3>Planos disponíveis</h3>
              {!ehAdmin && <span className="muted">Apenas administradores podem contratar</span>}
            </div>

            <div
              style={{
                padding: '16px 18px',
                display: 'grid',
                gap: 14,
                gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              }}
            >
              {planos
                .filter((plano) => !plano.interno)
                .map((plano) => {
                const atual = assinatura.plano.id === plano.id
                return (
                  <div
                    key={plano.id}
                    className="card"
                    style={{
                      padding: 16,
                      display: 'grid',
                      gap: 10,
                      borderColor: atual ? 'var(--brand, #5500B2)' : undefined,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <strong>{plano.nome}</strong>
                      {atual && <span className="pill pill-green">Atual</span>}
                    </div>
                    <span className="chip">{formatarPreco(plano.preco_mensal)}/mês</span>
                    <ul style={{ listStyle: 'none', display: 'grid', gap: 6, margin: 0, padding: 0 }}>
                      <li style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                        <IconCheck size={14} /> {textoLimite(plano.max_usuarios, 'usuários')}
                      </li>
                      <li style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                        <IconCheck size={14} />{' '}
                        {plano.max_storage_mb ? `${(plano.max_storage_mb / 1024).toFixed(0)} GB de armazenamento` : 'Armazenamento ilimitado'}
                      </li>
                    </ul>
                    <button
                      type="button"
                      className={atual ? 'btn-ghost' : 'btn-primary'}
                      disabled={!ehAdmin || atual || solicitando !== null}
                      onClick={() => void assinar(plano.id)}
                    >
                      {solicitando === plano.id ? 'Solicitando...' : atual ? 'Plano atual' : 'Assinar'}
                    </button>
                  </div>
                )
              })}
            </div>
          </section>
        </>
      )}

      {ehFocusAdmin && (
        <section className="panel" style={{ marginTop: 16 }}>
          <div className="panel-head">
            <h3>Gerenciar assinatura de empresa</h3>
            <span className="muted">Visível apenas para administradores Focus</span>
          </div>

          <form className="form-grid" onSubmit={salvarAdmin} style={{ padding: '16px 18px' }}>
            <label className="field">
              <span>Empresa</span>
              <select value={empresaSel} onChange={(evento) => void selecionarEmpresa(evento.target.value)}>
                <option value="">Selecione...</option>
                {empresas.map((empresa) => (
                  <option key={empresa.id} value={empresa.id}>
                    {empresa.nome}
                  </option>
                ))}
              </select>
            </label>

            {adminAssinatura && (
              <>
                <div className="form-row">
                  <label className="field">
                    <span>Plano</span>
                    <select value={adminPlano} onChange={(evento) => setAdminPlano(evento.target.value)}>
                      {planos.map((plano) => (
                        <option key={plano.id} value={plano.id}>
                          {plano.nome}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label className="field">
                    <span>Status</span>
                    <select value={adminStatus} onChange={(evento) => setAdminStatus(evento.target.value)}>
                      {Object.keys(STATUS_LABEL).map((status) => (
                        <option key={status} value={status}>
                          {STATUS_LABEL[status]}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div className="form-row">
                  <label className="field">
                    <span>Fim do trial</span>
                    <input type="date" value={adminTrialFim} onChange={(evento) => setAdminTrialFim(evento.target.value)} />
                  </label>
                  <label className="field">
                    <span>Fim do período</span>
                    <input type="date" value={adminPeriodoFim} onChange={(evento) => setAdminPeriodoFim(evento.target.value)} />
                  </label>
                </div>

                <div className="form-actions">
                  <button type="submit" className="btn-primary" disabled={salvandoAdmin}>
                    {salvandoAdmin ? 'Salvando...' : 'Salvar assinatura'}
                  </button>
                </div>
              </>
            )}
          </form>
        </section>
      )}
    </div>
  )
}
