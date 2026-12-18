/**
 * Dashboard (Painel)
 *
 * Ponto de reorientação do Librarium: data do dia, resumo objetivo do que
 * importa hoje, três colunas (Agenda, Backlog, Mensalidades) com o item mais
 * urgente destacado na cor do tema e a faixa "Adicionados ao acervo".
 */
import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client'
import { podeAcessarModulo } from '../access'
import type {
  Arquivo,
  BacklogItem,
  DashboardResumo,
  Mensalidade,
  TarefaPessoal,
  Usuario,
} from '../api/types'
import {
  BrandMark,
  GeoBacklog,
  GeoBilling,
  GeoCalendar,
  GeoChatbots,
  GeoFiles,
  GeoNotebooks,
  IconChevronRight,
  IconRefresh,
} from './icons'
import { MagicBentoCard } from './MagicBento'
import type { Section } from './Shell'

interface DashboardProps {
  usuario: Usuario
  onNavigate: (s: Section) => void
}

function formatarHora(iso: string): string {
  return new Date(iso).toLocaleTimeString('pt-BR', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatarDiaCurto(iso: string): string {
  return new Date(iso).toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: 'short',
  })
}

function formatarDiaData(iso: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso)
  if (match) {
    return new Date(
      Number(match[1]),
      Number(match[2]) - 1,
      Number(match[3]),
    ).toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: 'short',
    })
  }
  return formatarDiaCurto(iso)
}

function formatarMoeda(valor: number): string {
  return valor.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

function formatarTamanho(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function extensaoCurta(mime: string, caminho: string): string {
  const ponto = caminho.lastIndexOf('.')
  if (ponto !== -1 && ponto < caminho.length - 1) {
    return caminho.slice(ponto + 1).toUpperCase().slice(0, 6)
  }
  const barra = mime.indexOf('/')
  return barra !== -1 ? mime.slice(barra + 1).toUpperCase().slice(0, 6) : 'ARQ'
}

const PRIORIDADE_PESO: Record<BacklogItem['prioridade'], number> = {
  ALTA: 0,
  MEDIA: 1,
  BAIXA: 2,
}

const STATUS_MENSALIDADE_PESO: Record<Mensalidade['status_pagamento'], number> = {
  ATRASADO: 0,
  PENDENTE: 1,
  PAGO: 2,
}

function montarFraseResumo(resumo: DashboardResumo | null, nome: string): string {
  if (!resumo) return `Bem-vindo de volta, ${nome}.`

  const partes: string[] = []

  if (resumo.reunioes_hoje > 0) {
    partes.push(
      resumo.reunioes_hoje === 1
        ? '1 reunião marcada para hoje'
        : `${resumo.reunioes_hoje} reuniões marcadas para hoje`,
    )
  }

  if (resumo.mensalidades_pendentes > 0) {
    const qtd =
      resumo.mensalidades_pendentes === 1
        ? '1 mensalidade pendente'
        : `${resumo.mensalidades_pendentes} mensalidades pendentes`
    const valor =
      resumo.mensalidades_valor_pendente > 0
        ? ` (${formatarMoeda(resumo.mensalidades_valor_pendente)})`
        : ''
    partes.push(`${qtd}${valor}`)
  }

  if (partes.length === 0 && resumo.itens_backlog_pendentes > 0) {
    partes.push(
      resumo.itens_backlog_pendentes === 1
        ? '1 demanda aguardando no backlog'
        : `${resumo.itens_backlog_pendentes} demandas aguardando no backlog`,
    )
  }

  if (partes.length === 0) {
    return `Dia tranquilo, ${nome}. Nenhuma reunião ou cobrança pendente hoje.`
  }

  const texto =
    partes.length === 1
      ? partes[0]
      : `${partes.slice(0, -1).join(', ')} e ${partes[partes.length - 1]}`

  return `${nome}, hoje há ${texto}.`
}

export default function Dashboard({ usuario, onNavigate }: DashboardProps) {
  const [resumo, setResumo] = useState<DashboardResumo | null>(null)
  const [tarefas, setTarefas] = useState<TarefaPessoal[]>([])
  const [backlogs, setBacklogs] = useState<BacklogItem[]>([])
  const [mensalidades, setMensalidades] = useState<Mensalidade[]>([])
  const [arquivos, setArquivos] = useState<Arquivo[]>([])
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(true)

  const ehAdmin = usuario.perfil === 'ADMIN'

  useEffect(() => {
    let ativo = true

    async function carregar() {
      setCarregando(true)
      setErro(null)

      // Cada bloco do painel depende de um módulo diferente. Consultamos
      // apenas os permitidos e toleramos falhas individuais (allSettled):
      // um 403 em Mensalidades, por exemplo, não derruba o painel inteiro.
      const [resumoR, tarefasR, backlogsR, mensalidadesR, arquivosR] =
        await Promise.allSettled([
          api.dashboard.resumo(),
          podeAcessarModulo(usuario, 'calendar')
            ? api.tarefas.minhas({ limit: 8 })
            : Promise.resolve(null),
          podeAcessarModulo(usuario, 'backlogs')
            ? api.backlog.list({ limit: 12 })
            : Promise.resolve(null),
          ehAdmin && podeAcessarModulo(usuario, 'mensalidades')
            ? api.mensalidades.list({ limit: 12 })
            : Promise.resolve(null),
          podeAcessarModulo(usuario, 'files')
            ? api.arquivos.list({ limit: 6 })
            : Promise.resolve(null),
        ])

      if (!ativo) return

      if (resumoR.status === 'rejected') {
        const motivo = resumoR.reason
        setErro(
          motivo instanceof ApiError ? motivo.message : 'Não foi possível carregar o painel.',
        )
      } else {
        setResumo(resumoR.value)
        setTarefas(tarefasR.status === 'fulfilled' && tarefasR.value ? tarefasR.value.items : [])
        setBacklogs(backlogsR.status === 'fulfilled' && backlogsR.value ? backlogsR.value.items : [])
        setMensalidades(
          mensalidadesR.status === 'fulfilled' && mensalidadesR.value
            ? mensalidadesR.value.items
            : [],
        )
        setArquivos(arquivosR.status === 'fulfilled' && arquivosR.value ? arquivosR.value.items : [])
      }
      setCarregando(false)
    }

    void carregar()
    return () => {
      ativo = false
    }
  }, [ehAdmin, usuario])

  const agora = new Date()
  const diaNumero = String(agora.getDate()).padStart(2, '0')
  const mesAbrev = agora
    .toLocaleDateString('pt-BR', { month: 'short' })
    .replace('.', '')
    .toUpperCase()
  const diaSemana = agora
    .toLocaleDateString('pt-BR', { weekday: 'long' })
    .replace('-feira', '')
    .toUpperCase()
  const primeiroNome = usuario.nome_completo.split(' ')[0]

  // Ordenação editorial para cada coluna (mais urgente primeiro)
  const agendaItens: {
    id: string
    titulo: string
    detalhe: string
    badge: string
  }[] = [
    ...(resumo?.proximas_reunioes ?? []).map((r) => ({
      id: `reuniao-${r.id}`,
      titulo: r.titulo,
      detalhe: `${formatarDiaCurto(r.data_hora_inicio)} · Reunião`,
      badge: formatarHora(r.data_hora_inicio),
    })),
    ...tarefas
      .filter((t) => t.status !== 'CONCLUIDA')
      .map((t) => ({
        id: `tarefa-${t.id}`,
        titulo: t.titulo,
        detalhe: t.data_limite
          ? `Limite ${formatarDiaCurto(t.data_limite)}`
          : 'Tarefa pessoal',
        badge: t.status === 'EM_ANDAMENTO' ? 'ANDAMENTO' : 'TAREFA',
      })),
  ].slice(0, 5)

  const backlogItens = [...backlogs]
    .filter((item) => item.status !== 'CONCLUIDO')
    .sort((a, b) => PRIORIDADE_PESO[a.prioridade] - PRIORIDADE_PESO[b.prioridade])
    .slice(0, 5)

  const mensalidadeItens = [...mensalidades]
    .filter((m) => m.status_pagamento !== 'PAGO')
    .sort((a, b) => {
      const diffStatus =
        STATUS_MENSALIDADE_PESO[a.status_pagamento] -
        STATUS_MENSALIDADE_PESO[b.status_pagamento]
      if (diffStatus !== 0) return diffStatus
      return (
        new Date(a.data_vencimento).getTime() - new Date(b.data_vencimento).getTime()
      )
    })
    .slice(0, 5)

  if (carregando) {
    return (
      <div className="page home-page">
        <div className="empty-state">
          <span className="spinner" />
          Carregando painel...
        </div>
      </div>
    )
  }

  if (erro) {
    return (
      <div className="page home-page">
        <div className="empty-state">
          <p className="form-error" role="alert">
            {erro}
          </p>
          <button
            type="button"
            className="btn-ghost"
            onClick={() => window.location.reload()}
          >
            <IconRefresh size={16} /> Tentar novamente
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="page home-page">
      <header className="today-band">
        <div className="today-date">
          <span className="today-day">{diaNumero}</span>
          <div className="today-meta">
            <span>{mesAbrev}</span>
            <span>{diaSemana}</span>
          </div>
        </div>
        <div className="today-brief">
          <h1 className="today-sentence">{montarFraseResumo(resumo, primeiroNome)}</h1>
          <div className="today-counts">
            <span>
              <b>{resumo?.arquivos ?? 0}</b> no acervo
            </span>
            <span>
              <b>{resumo?.itens_backlog_pendentes ?? 0}</b> em backlog
            </span>
            <span>
              <b>{resumo?.tarefas_pendentes ?? 0}</b> tarefas abertas
            </span>
          </div>
        </div>
      </header>

      <section className="home-triptych" aria-label="Resumo operacional">
        {/* Coluna 1: Agenda */}
        <div className="triptych-col">
          <div className="col-head">
            <h2>
              <GeoCalendar size={13} />
              <span>Agenda</span>
              <b className="col-count">{agendaItens.length}</b>
            </h2>
            <button
              type="button"
              className="col-link"
              onClick={() => onNavigate('calendar')}
            >
              Abrir <IconChevronRight size={14} />
            </button>
          </div>
          <div className="col-list">
            {agendaItens.length === 0 ? (
              <p className="col-empty">Nenhuma reunião ou tarefa pendente.</p>
            ) : (
              agendaItens.map((item, idx) => (
                <button
                  type="button"
                  key={item.id}
                  className={`col-item${idx === 0 ? ' urgent' : ''}`}
                  onClick={() => onNavigate('calendar')}
                >
                  <div className="col-item-top">
                    <span className="col-item-tag">{item.badge}</span>
                    <span className="col-item-meta">{item.detalhe}</span>
                  </div>
                  <strong className="col-item-title">{item.titulo}</strong>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Coluna 2: Backlog */}
        <div className="triptych-col">
          <div className="col-head">
            <h2>
              <GeoBacklog size={13} />
              <span>Sessões</span>
              <b className="col-count">{backlogItens.length}</b>
            </h2>
            <button
              type="button"
              className="col-link"
              onClick={() => onNavigate('backlogs')}
            >
              Abrir <IconChevronRight size={14} />
            </button>
          </div>
          <div className="col-list">
            {backlogItens.length === 0 ? (
              <p className="col-empty">Nenhuma demanda aberta no backlog.</p>
            ) : (
              backlogItens.map((item, idx) => (
                <button
                  type="button"
                  key={item.id}
                  className={`col-item${idx === 0 ? ' urgent' : ''}`}
                  onClick={() => onNavigate('backlogs')}
                >
                  <div className="col-item-top">
                    <span className="col-item-tag">{item.prioridade}</span>
                    <span className="col-item-meta">{item.tipo}</span>
                  </div>
                  <strong className="col-item-title">{item.titulo}</strong>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Coluna 3: Mensalidades (apenas administradores) */}
        {ehAdmin && (
          <div className="triptych-col">
            <div className="col-head">
              <h2>
                <GeoBilling size={13} />
                <span>Mensalidades</span>
                <b className="col-count">{mensalidadeItens.length}</b>
              </h2>
              <button
                type="button"
                className="col-link"
                onClick={() => onNavigate('mensalidades')}
              >
                Abrir <IconChevronRight size={14} />
              </button>
            </div>
            <div className="col-list">
              {mensalidadeItens.length === 0 ? (
                <p className="col-empty">Nenhuma mensalidade em aberto.</p>
              ) : (
                mensalidadeItens.map((m, idx) => (
                  <button
                    type="button"
                    key={m.id}
                    className={`col-item${idx === 0 ? ' urgent' : ''}`}
                    onClick={() => onNavigate('mensalidades')}
                  >
                    <div className="col-item-top">
                      <span className="col-item-tag">{m.status_pagamento}</span>
                      <span className="col-item-meta">
                        vence {formatarDiaData(m.data_vencimento)}
                      </span>
                    </div>
                    <div className="col-item-row">
                      <strong className="col-item-title">{m.nome_cliente}</strong>
                      <span className="col-item-value">{formatarMoeda(m.valor)}</span>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        )}
      </section>

      <section className="acervo-band" aria-label="Adicionados ao acervo">
        <div className="col-head">
          <h2>
            <GeoFiles size={13} />
            <span>Adicionados ao acervo</span>
          </h2>
          <button
            type="button"
            className="col-link"
            onClick={() => onNavigate('files')}
          >
            Ver biblioteca <IconChevronRight size={14} />
          </button>
        </div>

        {arquivos.length === 0 ? (
          <div className="acervo-empty">
            <span className="acervo-empty-mark" aria-hidden="true">
              <BrandMark size={44} />
            </span>
            <p>Nenhum arquivo adicionado ao acervo ainda.</p>
            <button
              type="button"
              className="link"
              onClick={() => onNavigate('files')}
            >
              Abrir biblioteca
            </button>
          </div>
        ) : (
          <div className="acervo-list">
            {arquivos.map((arquivo) => (
              <button
                type="button"
                key={arquivo.id}
                className="acervo-row"
                onClick={() => onNavigate('files')}
              >
                <span className="acervo-ext">
                  {extensaoCurta(arquivo.tipo_mime, arquivo.caminho_arquivo)}
                </span>
                <strong className="acervo-title">{arquivo.titulo}</strong>
                <span className="acervo-cat">{arquivo.categoria ?? 'Acervo'}</span>
                <span className="acervo-size">
                  {formatarTamanho(arquivo.tamanho_bytes)}
                </span>
                <span className="acervo-date">
                  {formatarDiaCurto(arquivo.data_upload)}
                </span>
              </button>
            ))}
          </div>
        )}
      </section>

      <section className="quick-band" aria-label="Acesso rápido aos módulos">
        <div className="col-head">
          <h2>
            <span>Acesso rápido</span>
          </h2>
        </div>
        <div className="quick-bento">
          <MagicBentoCard className="bento-wide" onClick={() => onNavigate('files')}>
            <span className="bento-icon">
              <GeoFiles size={22} />
            </span>
            <span className="bento-body">
              <strong>Arquivos</strong>
              <span>Documentos, pastas e links</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>

          <MagicBentoCard onClick={() => onNavigate('calendar')}>
            <span className="bento-icon">
              <GeoCalendar size={22} />
            </span>
            <span className="bento-body">
              <strong>Agenda</strong>
              <span>Reuniões e tarefas</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>

          <MagicBentoCard onClick={() => onNavigate('mensalidades')}>
            <span className="bento-icon">
              <GeoBilling size={22} />
            </span>
            <span className="bento-body">
              <strong>Mensalidades</strong>
              <span>Vencimentos e pagamentos</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>

          <MagicBentoCard onClick={() => onNavigate('backlogs')}>
            <span className="bento-icon">
              <GeoBacklog size={22} />
            </span>
            <span className="bento-body">
              <strong>Sessões</strong>
              <span>Demandas e prioridades</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>

          <MagicBentoCard onClick={() => onNavigate('notebooks')}>
            <span className="bento-icon">
              <GeoNotebooks size={22} />
            </span>
            <span className="bento-body">
              <strong>Notebooks</strong>
              <span>Documentação interna</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>

          <MagicBentoCard className="bento-wide" onClick={() => onNavigate('chatbots')}>
            <span className="bento-icon">
              <GeoChatbots size={22} />
            </span>
            <span className="bento-body">
              <strong>Assistente IA</strong>
              <span>Bots ativos da equipe</span>
            </span>
            <IconChevronRight size={14} className="bento-arrow" />
          </MagicBentoCard>
        </div>
      </section>
    </div>
  )
}
