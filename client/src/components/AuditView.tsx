import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Auditoria } from '../api/types'
import PageHeader from './PageHeader'
import { IconRefresh } from './icons'

function fmtData(iso: string) {
  return new Date(iso).toLocaleString('pt-BR')
}

function fmtDetalhes(d: string | null) {
  if (!d) return '—'
  try {
    const obj = JSON.parse(d)
    return Object.entries(obj)
      .map(([k, v]) => `${k}: ${v}`)
      .join(' · ')
  } catch {
    return d
  }
}

export default function AuditView() {
  const [itens, setItens] = useState<Auditoria[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [entidade, setEntidade] = useState('')
  const [acao, setAcao] = useState('')

  async function carregar() {
    setCarregando(true)
    setErro(null)
    try {
      const pagina = await api.auditoria.list({
        limit: 100,
        entidade: entidade || undefined,
        acao: acao || undefined,
      })
      setItens(pagina.items)
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Não foi possível carregar a auditoria.')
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

  return (
    <div className="page">
      <PageHeader
        title="Auditoria"
        subtitle="Trilha básica de ações importantes no sistema."
        actions={
          <button type="button" className="btn-ghost" onClick={() => void carregar()}>
            <IconRefresh size={16} />
            <span>Atualizar</span>
          </button>
        }
      />

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="filters-row" style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
          <label className="field" style={{ minWidth: 220 }}>
            <span>Entidade</span>
            <input
              value={entidade}
              onChange={(e) => setEntidade(e.target.value)}
              placeholder="Ex.: usuario"
            />
          </label>
          <label className="field" style={{ minWidth: 220 }}>
            <span>Ação</span>
            <input
              value={acao}
              onChange={(e) => setAcao(e.target.value)}
              placeholder="Ex.: login, criar, atualizar"
            />
          </label>
          <div className="field" style={{ alignSelf: 'end' }}>
            <span>&nbsp;</span>
            <button type="button" className="btn-primary" onClick={() => void carregar()}>
              Filtrar
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        {erro && <div className="form-error" style={{ marginBottom: 12 }}>{erro}</div>}
        {carregando ? (
          <div className="muted" style={{ padding: 16, display: 'flex', gap: 10, alignItems: 'center' }}>
            <span className="spinner" /> Carregando auditoria...
          </div>
        ) : itens.length === 0 ? (
          <div className="muted" style={{ padding: 16 }}>Nenhum registro de auditoria encontrado.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Quando</th>
                  <th>Usuário</th>
                  <th>Ação</th>
                  <th>Entidade</th>
                  <th>Detalhes</th>
                </tr>
              </thead>
              <tbody>
                {itens.map((item) => (
                  <tr key={item.id}>
                    <td>{fmtData(item.criado_em)}</td>
                    <td>{item.usuario_nome || (item.usuario_id ? `#${item.usuario_id}` : 'Sistema')}</td>
                    <td><span className="pill">{item.acao}</span></td>
                    <td>{item.entidade}{item.entidade_id ? ` #${item.entidade_id}` : ''}</td>
                    <td className="muted" style={{ maxWidth: 420 }}>{fmtDetalhes(item.detalhes)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
