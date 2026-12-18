import { useEffect, useMemo, useState } from 'react'
import type { ComponentType } from 'react'
import { api, ApiError } from '../api/client'
import type { Assinatura, ModuloAcesso, Plano, Usuario } from '../api/types'
import { podeAcessarModulo } from '../access'
import Modal from './Modal'
import {
  GeoAssinatura,
  GeoAudit,
  GeoBacklog,
  GeoBilling,
  GeoCalendar,
  GeoChatbots,
  GeoEmpresas,
  GeoFiles,
  GeoHome,
  GeoNotebooks,
  GeoTeam,
  IconCheck,
} from './icons'

interface TreinamentoProps {
  /** Usuário autenticado no primeiro acesso. */
  usuario: Usuario
  /** Recebe o usuário atualizado após concluir o treinamento. */
  onConcluir: (usuario: Usuario) => void
}

interface Passo {
  modulo: ModuloAcesso
  titulo: string
  texto: string
  icon: ComponentType<{ size?: number }>
}

/** Roteiro do treinamento, na ordem dos módulos do sistema. */
const PASSOS: Passo[] = [
  {
    modulo: 'home',
    titulo: 'Painel',
    texto: 'Seu ponto de partida: indicadores do acervo, próximas reuniões e novidades do workspace.',
    icon: GeoHome,
  },
  {
    modulo: 'files',
    titulo: 'Arquivos',
    texto: 'Centralize documentos e links do time, organizados por categorias e pastas.',
    icon: GeoFiles,
  },
  {
    modulo: 'calendar',
    titulo: 'Agenda',
    texto: 'Agende reuniões com participantes e acompanhe suas tarefas pessoais com prazos.',
    icon: GeoCalendar,
  },
  {
    modulo: 'backlogs',
    titulo: 'Sessões',
    texto: 'Acompanhe demandas em kanbans por sessão, do pedido à conclusão.',
    icon: GeoBacklog,
  },
  {
    modulo: 'notebooks',
    titulo: 'Notebooks',
    texto: 'Documentação viva: notas internas com grupos, títulos, conteúdo e tags.',
    icon: GeoNotebooks,
  },
  {
    modulo: 'chatbots',
    titulo: 'Assistente IA',
    texto: 'Configure assistentes de IA, converse com eles e avalie as respostas.',
    icon: GeoChatbots,
  },
  {
    modulo: 'team',
    titulo: 'Equipe',
    texto: 'Gerencie usuários, setores, permissões e convites do seu workspace.',
    icon: GeoTeam,
  },
  {
    modulo: 'assinatura',
    titulo: 'Assinatura',
    texto: 'Acompanhe seu plano, o trial e os limites de usuários e armazenamento.',
    icon: GeoAssinatura,
  },
  {
    modulo: 'empresas',
    titulo: 'Empresas',
    texto: 'Cadastro das empresas atendidas pela plataforma (interno Focus).',
    icon: GeoEmpresas,
  },
  {
    modulo: 'mensalidades',
    titulo: 'Mensalidades',
    texto: 'Controle financeiro dos clientes, com vencimentos e pagamentos.',
    icon: GeoBilling,
  },
  {
    modulo: 'audit',
    titulo: 'Auditoria',
    texto: 'Trilha das ações importantes realizadas no sistema.',
    icon: GeoAudit,
  },
]

/** Formata o preço mensal em reais. */
function formatarPreco(valor: number | string): string {
  const numero = Number(valor)
  if (!numero) return 'Sob consulta'
  return numero.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

/** Limite em texto (0 = ilimitado). */
function textoLimite(valor: number, sufixo: string): string {
  return valor ? `${valor} ${sufixo}` : 'Ilimitado'
}

/**
 * Treinamento guiado do primeiro acesso.
 *
 * Percorre os módulos disponíveis para o usuário e, ao final, apresenta a
 * proposta de assinatura. Se o usuário fechar a proposta, recebe a oferta do
 * trial gratuito. Concluído o fluxo (ou fechado o trial), a flag do usuário é
 * marcada para não repetir.
 */
export default function Treinamento({ usuario, onConcluir }: TreinamentoProps) {
  const passos = useMemo(
    () => PASSOS.filter((passo) => podeAcessarModulo(usuario, passo.modulo)),
    [usuario],
  )

  const [indice, setIndice] = useState(0)
  const [fase, setFase] = useState<'tour' | 'plano' | 'trial'>('tour')
  const [planos, setPlanos] = useState<Plano[]>([])
  const [assinatura, setAssinatura] = useState<Assinatura | null>(null)
  const [carregando, setCarregando] = useState(false)
  const [assinando, setAssinando] = useState<number | null>(null)
  const [mensagem, setMensagem] = useState<string | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [salvando, setSalvando] = useState(false)

  const ehAdmin = usuario.perfil === 'ADMIN'
  const passo = passos[indice]
  const ultimoPasso = indice >= passos.length - 1

  // Carrega o catálogo ao chegar na proposta e a assinatura ao chegar no trial.
  useEffect(() => {
    let ativo = true

    async function carregar() {
      setCarregando(true)
      setErro(null)
      try {
        if (fase === 'plano' && planos.length === 0) {
          const lista = await api.planos.list()
          if (ativo) setPlanos(lista)
        }
        if (fase === 'trial' && !assinatura) {
          const minha = await api.assinatura.minha()
          if (ativo) setAssinatura(minha)
        }
      } catch (falha) {
        if (ativo) {
          setErro(
            falha instanceof ApiError
              ? falha.message
              : 'Não foi possível carregar as informações.',
          )
        }
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    void carregar()
    return () => {
      ativo = false
    }
  }, [fase, planos.length, assinatura])

  /** Marca o treinamento como concluído no backend e fecha o wizard. */
  async function concluir() {
    if (salvando) return
    setSalvando(true)
    try {
      const atualizado = await api.usuarios.concluirTreinamento()
      onConcluir(atualizado)
    } catch {
      // Falha de rede: fecha localmente para não prender o usuário.
      onConcluir({ ...usuario, onboarding_concluido: true })
    } finally {
      setSalvando(false)
    }
  }

  /** Avança no tour; no último passo abre a proposta de plano (se admin). */
  function proximo() {
    if (!ultimoPasso) {
      setIndice((valor) => valor + 1)
      return
    }
    if (ehAdmin) setFase('plano')
    else void concluir()
  }

  /** Fechamento do wizard conforme a fase (proposta fecha para o trial). */
  function fechar() {
    if (fase === 'plano') {
      setFase('trial')
      return
    }
    void concluir()
  }

  /** Solicita a contratação de um plano dentro do treinamento. */
  async function assinar(planoId: number) {
    setAssinando(planoId)
    setErro(null)
    try {
      await api.assinatura.assinar(planoId)
      setMensagem(
        'Solicitação registrada! Seu plano será ativado após a confirmação do pagamento.',
      )
    } catch (falha) {
      setErro(
        falha instanceof ApiError ? falha.message : 'Não foi possível solicitar o plano.',
      )
    } finally {
      setAssinando(null)
    }
  }

  const titulo =
    fase === 'tour'
      ? 'Conheça o Librarium'
      : fase === 'plano'
        ? 'Escolha seu plano'
        : 'Comece grátis'

  return (
    <Modal titulo={titulo} onClose={fechar} fechavel>
      {fase === 'tour' && passo && (
        <div style={{ display: 'grid', gap: 18 }}>
          <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start' }}>
            <span className="sidebar-avatar" aria-hidden="true">
              <passo.icon size={18} />
            </span>
            <div>
              <strong style={{ fontSize: 16 }}>{passo.titulo}</strong>
              <p className="muted" style={{ marginTop: 6 }}>
                {passo.texto}
              </p>
            </div>
          </div>

          <div
            aria-label={`Passo ${indice + 1} de ${passos.length}`}
            style={{ display: 'flex', gap: 6 }}
          >
            {passos.map((_, posicao) => (
              <span
                key={posicao}
                style={{
                  height: 4,
                  flex: 1,
                  borderRadius: 4,
                  background:
                    posicao <= indice
                      ? 'var(--brand, #5500B2)'
                      : 'var(--surface-2, rgba(127,127,127,.25))',
                }}
              />
            ))}
          </div>

          <div className="form-actions">
            <button type="button" className="btn-ghost" onClick={fechar}>
              Pular
            </button>
            {indice > 0 && (
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setIndice((valor) => valor - 1)}
              >
                Voltar
              </button>
            )}
            <button type="button" className="btn-primary" onClick={proximo}>
              {ultimoPasso ? (ehAdmin ? 'Ver planos' : 'Concluir') : 'Próximo'}
            </button>
          </div>
        </div>
      )}

      {fase === 'plano' && (
        <div style={{ display: 'grid', gap: 16 }}>
          <p className="muted" style={{ margin: 0 }}>
            Seu workspace está no trial de 14 dias. Escolha um plano para continuar
            depois dele — ou feche esta janela e aproveite o trial.
          </p>

          {carregando && (
            <div className="muted" style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
              <span className="spinner" /> Carregando planos...
            </div>
          )}

          {erro && <div className="form-error">{erro}</div>}
          {mensagem && <div className="form-success">{mensagem}</div>}

          {planos.map((plano) => (
            <div
              key={plano.id}
              className="card"
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                gap: 12,
                flexWrap: 'wrap',
                padding: 14,
              }}
            >
              <div>
                <strong>{plano.nome}</strong>
                <p className="muted" style={{ marginTop: 4 }}>
                  {textoLimite(plano.max_usuarios, 'usuários')} ·{' '}
                  {plano.max_storage_mb
                    ? `${(plano.max_storage_mb / 1024).toFixed(0)} GB`
                    : 'Armazenamento ilimitado'}
                </p>
              </div>
              <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                <span className="chip">{formatarPreco(plano.preco_mensal)}/mês</span>
                <button
                  type="button"
                  className="btn-primary sm"
                  disabled={assinando !== null || Boolean(mensagem)}
                  onClick={() => void assinar(plano.id)}
                >
                  {assinando === plano.id ? 'Solicitando...' : 'Assinar'}
                </button>
              </div>
            </div>
          ))}

          <div className="form-actions">
            <button type="button" className="btn-ghost" onClick={() => setFase('trial')}>
              Agora não
            </button>
            {mensagem && (
              <button type="button" className="btn-primary" onClick={() => void concluir()}>
                Concluir
              </button>
            )}
          </div>
        </div>
      )}

      {fase === 'trial' && (
        <div style={{ display: 'grid', gap: 18 }}>
          <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start' }}>
            <span className="sidebar-avatar" aria-hidden="true">
              <IconCheck size={18} />
            </span>
            <div>
              <strong style={{ fontSize: 16 }}>Seu trial gratuito está ativo</strong>
              <p className="muted" style={{ marginTop: 6 }}>
                {assinatura?.dias_restantes_trial != null
                  ? `Você tem ${assinatura.dias_restantes_trial} dia(s) para explorar tudo.`
                  : 'Você tem 14 dias para explorar tudo.'}{' '}
                Ao final, escolha um plano na tela Assinatura para continuar criando
                usuários e enviando arquivos.
              </p>
            </div>
          </div>

          {assinatura && (
            <div className="card" style={{ padding: 14 }}>
              <span className="muted">Plano do trial</span>
              <p style={{ margin: '4px 0 0' }}>
                <strong>{assinatura.plano.nome}</strong> ·{' '}
                {textoLimite(assinatura.plano.max_usuarios, 'usuários')} ·{' '}
                {assinatura.plano.max_storage_mb
                  ? `${(assinatura.plano.max_storage_mb / 1024).toFixed(0)} GB`
                  : 'Armazenamento ilimitado'}
              </p>
            </div>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="btn-ghost"
              onClick={() => setFase('plano')}
            >
              Ver planos
            </button>
            <button
              type="button"
              className="btn-primary"
              disabled={salvando}
              onClick={() => void concluir()}
            >
              {salvando ? 'Salvando...' : 'Começar a usar'}
            </button>
          </div>
        </div>
      )}
    </Modal>
  )
}
