import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { ComponentType, FormEvent, PointerEvent as ReactPointerEvent } from 'react'
import { api } from '../api/client'
import type { ModuloAcesso, Notificacao, ResultadoBusca, Usuario } from '../api/types'
import { labelTipoAcesso, podeAcessarModulo } from '../access'
import {
  BrandMark,
  GeoBacklog,
  GeoBilling,
  GeoCalendar,
  GeoChatbots,
  GeoEmpresas,
  GeoAssinatura,
  GeoFiles,
  GeoHome,
  GeoNotebooks,
  GeoTeam,
  GeoAudit,
  IconBell,
  IconCheck,
  IconLogout,
  IconRefresh,
  IconSearch,
  IconTrash,
  IconX,
} from './icons'
import Dashboard from './Dashboard'
import Librarium from './Librarium'
import CalendarView from './CalendarView'
import Empresas from './Empresas'
import Assinatura from './Assinatura'
import Treinamento from './Treinamento'
import EmpresaPicker from './EmpresaPicker'
import Mensalidades from './Mensalidades'
import Backlogs from './Backlogs'
import Chatbots from './Chatbots'
import Modal from './Modal'
import Notebooks from './Notebooks'
import Team from './Team'
import AuditView from './AuditView'
import ThemePicker from './ThemePicker'
import { Toast } from './Toast'
import { ErrorBoundary } from './ErrorBoundary'

export type Section =
  | 'home'
  | 'files'
  | 'calendar'
  | 'empresas'
  | 'assinatura'
  | 'mensalidades'
  | 'backlogs'
  | 'notebooks'
  | 'chatbots'
  | 'team'
  | 'audit'

interface ShellProps {
  /** Usuário autenticado, usado no cabeçalho e no controle de permissões. */
  usuario: Usuario
  /** Atualiza o usuário na raiz após editar o próprio perfil. */
  onUsuarioAtualizado: (usuario: Usuario) => void
  onLogout: () => void
}

/** Itens fixos da navegação lateral com formas geométricas próprias. */
const nav: {
  id: Section
  label: string
  icon: ComponentType<{ size?: number }>
  modulo: ModuloAcesso
}[] = [
  { id: 'home', label: 'Início', icon: GeoHome, modulo: 'home' },
  { id: 'files', label: 'Arquivos', icon: GeoFiles, modulo: 'files' },
  { id: 'calendar', label: 'Agenda', icon: GeoCalendar, modulo: 'calendar' },
  { id: 'empresas', label: 'Empresas', icon: GeoEmpresas, modulo: 'empresas' },
  { id: 'assinatura', label: 'Assinatura', icon: GeoAssinatura, modulo: 'assinatura' },
  { id: 'mensalidades', label: 'Mensalidades', icon: GeoBilling, modulo: 'mensalidades' },
  { id: 'backlogs', label: 'Sessões', icon: GeoBacklog, modulo: 'backlogs' },
  { id: 'notebooks', label: 'Notebooks', icon: GeoNotebooks, modulo: 'notebooks' },
  { id: 'chatbots', label: 'Assistente IA', icon: GeoChatbots, modulo: 'chatbots' },
  { id: 'team', label: 'Equipe', icon: GeoTeam, modulo: 'team' },
  { id: 'audit', label: 'Auditoria', icon: GeoAudit, modulo: 'audit' },
]

/** Título, subtítulo e placeholder de busca de cada seção. */
const meta: Record<Section, { title: string; subtitle: string; placeholder: string }> = {
  home: {
    title: 'Painel',
    subtitle: 'Acervo e operação do dia',
    placeholder: 'Buscar arquivos, reuniões, demandas, notebooks...',
  },
  files: {
    title: 'Arquivos',
    subtitle: 'Biblioteca de arquivos e links do acervo',
    placeholder: 'Pesquisar arquivos e links',
  },
  calendar: {
    title: 'Agenda',
    subtitle: 'Reuniões e tarefas pessoais',
    placeholder: 'Pesquisar compromissos',
  },
  empresas: {
    title: 'Empresas',
    subtitle: 'Cadastro das empresas da plataforma',
    placeholder: 'Pesquisar empresas',
  },
  assinatura: {
    title: 'Assinatura',
    subtitle: 'Plano, trial e limites do workspace',
    placeholder: 'Pesquisar no sistema',
  },
  mensalidades: {
    title: 'Mensalidades',
    subtitle: 'Controle financeiro de clientes',
    placeholder: 'Pesquisar no sistema',
  },
  backlogs: {
    title: 'Sessões',
    subtitle: 'Kanbans do backlog organizados por sessão',
    placeholder: 'Pesquisar nas Sessões',
  },
  notebooks: {
    title: 'Notebooks',
    subtitle: 'Documentação interna',
    placeholder: 'Pesquisar notebooks',
  },
  chatbots: {
    title: 'Assistente IA',
    subtitle: 'Bots ativos da Focus',
    placeholder: 'Pesquisar bots',
  },
  team: {
    title: 'Equipe',
    subtitle: 'Usuários, setores e permissões',
    placeholder: 'Pesquisar usuários e setores',
  },
  audit: {
    title: 'Auditoria',
    subtitle: 'Trilha de ações do sistema',
    placeholder: 'Pesquisar no sistema',
  },
}

/** Converte o tipo retornado pela busca global para a seção correspondente. */
function secaoDoResultado(tipo: string): Section | null {
  switch (tipo) {
    case 'arquivo':
    case 'link':
    case 'categoria':
    case 'pasta':
      return 'files'
    case 'backlog':
      return 'backlogs'
    case 'reuniao':
    case 'tarefa':
      return 'calendar'
    case 'mensalidade':
      return 'mensalidades'
    case 'notebook':
      return 'notebooks'
    case 'usuario':
    case 'setor':
      return 'team'
    case 'notificacao':
      return 'home'
    default:
      return null
  }
}

/** Converte o link de uma notificação em uma seção interna. */
function secaoDoLink(link: string | null): Section | null {
  if (!link) return null
  if (link.includes('mensalidade') || link.includes('financeiro')) return 'mensalidades'
  if (link.includes('agenda') || link.includes('reuniao') || link.includes('tarefa')) {
    return 'calendar'
  }
  if (link.includes('backlog')) return 'backlogs'
  if (link.includes('arquivo') || link.includes('biblioteca')) return 'files'
  if (link.includes('notebook')) return 'notebooks'
  if (link.includes('chat')) return 'chatbots'
  if (link.includes('equipe') || link.includes('usuario')) return 'team'
  return null
}

/** Formata a data de uma notificação de forma curta. */
function dataCurta(iso: string): string {
  return new Date(iso).toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** Seções válidas para deep-link via hash (#/files, #/backlogs...). */
const SECOES = new Set<Section>([
  'home',
  'files',
  'calendar',
  'empresas',
  'assinatura',
  'mensalidades',
  'backlogs',
  'notebooks',
  'chatbots',
  'team',
  'audit',
])

/** Lê a seção pedida na URL, se for válida. */
function secaoDoHash(): Section | null {
  const hash = window.location.hash.replace(/^#\/?/, '')
  return SECOES.has(hash as Section) ? (hash as Section) : null
}

export default function Shell({
  usuario,
  onUsuarioAtualizado,
  onLogout,
}: ShellProps) {
  const [section, setSection] = useState<Section>(() => secaoDoHash() ?? 'home')
  const [menuAberto, setMenuAberto] = useState(false)
  // Remonta o Dashboard ao voltar para o painel, forçando dados frescos.
  const [dashboardVersao, setDashboardVersao] = useState(0)

  // Indicador deslizante da navegação (movimento-assinatura)
  const navListRef = useRef<HTMLDivElement>(null)
  const navBtnRefs = useRef<Partial<Record<Section, HTMLButtonElement | null>>>({})
  const [indicator, setIndicator] = useState<{ y: number; h: number; ready: boolean }>({
    y: 0,
    h: 40,
    ready: false,
  })

  // Busca global
  const [termo, setTermo] = useState('')
  const [resultados, setResultados] = useState<ResultadoBusca[]>([])
  const [buscando, setBuscando] = useState(false)
  const [buscaAberta, setBuscaAberta] = useState(false)
  const [erroBusca, setErroBusca] = useState<string | null>(null)
  // No mobile a barra vira um botão que abre a busca em modal.
  const [buscaMobileAberta, setBuscaMobileAberta] = useState(false)

  // Notificações
  const [notificacoes, setNotificacoes] = useState<Notificacao[]>([])
  // Contagem agregada do backend: não depende do lote carregado no sino.
  const [notificacoesNaoLidas, setNotificacoesNaoLidas] = useState(0)
  const [notificacoesAbertas, setNotificacoesAbertas] = useState(false)
  const [carregandoNotificacoes, setCarregandoNotificacoes] = useState(false)

  // Edição do próprio perfil
  const [perfilAberto, setPerfilAberto] = useState(false)
  const [perfilNome, setPerfilNome] = useState('')
  const [perfilCargo, setPerfilCargo] = useState('')
  const [salvandoPerfil, setSalvandoPerfil] = useState(false)
  const [erroPerfil, setErroPerfil] = useState<string | null>(null)

  // Alteração de senha dentro do modal de perfil
  // Troca de senha obrigatória (ex.: primeiro acesso após convite).
  const [obSenhaAtual, setObSenhaAtual] = useState('')
  const [obNovaSenha, setObNovaSenha] = useState('')
  const [obConfirmar, setObConfirmar] = useState('')
  const [obErro, setObErro] = useState<string | null>(null)
  const [obSalvando, setObSalvando] = useState(false)

  const [senhaAtual, setSenhaAtual] = useState('')
  const [novaSenha, setNovaSenha] = useState('')
  const [confirmarSenha, setConfirmarSenha] = useState('')
  const [alterandoSenha, setAlterandoSenha] = useState(false)
  const [erroSenha, setErroSenha] = useState<string | null>(null)
  const [sucessoSenha, setSucessoSenha] = useState<string | null>(null)

  const buscaRef = useRef<HTMLDivElement>(null)
  const buscaInputRef = useRef<HTMLInputElement>(null)
  const notificacoesRef = useRef<HTMLDivElement>(null)
  const contentRef = useRef<HTMLElement>(null)
  const asideRef = useRef<HTMLElement>(null)
  // Estado do arraste do bottom sheet: posição inicial e deslocamento atual.
  const arrasteRef = useRef<{ inicioY: number; deslocamento: number; ativo: boolean } | null>(
    null,
  )

  const visibleNav = useMemo(
    () => nav.filter((item) => podeAcessarModulo(usuario, item.modulo)),
    [usuario],
  )

  const inicial = usuario.nome_completo.charAt(0).toUpperCase()

  // Fecha o menu ao voltar para o layout desktop (evita backdrop preso).
  useEffect(() => {
    const consulta = window.matchMedia('(min-width: 901px)')
    function aoMudar(evento: MediaQueryListEvent) {
      if (evento.matches) setMenuAberto(false)
    }
    consulta.addEventListener('change', aoMudar)
    return () => consulta.removeEventListener('change', aoMudar)
  }, [])

  // Com o menu mobile aberto: Esc fecha, o foco fica contido no sheet e o
  // conteúdo do fundo não rola.
  useEffect(() => {
    if (!menuAberto) return
    const anterior = document.activeElement as HTMLElement | null
    const sidebar = asideRef.current
    const focoInicial =
      sidebar?.querySelector<HTMLElement>('.nav-item.active') ??
      sidebar?.querySelector<HTMLElement>('button')
    focoInicial?.focus()

    function aoTeclar(evento: KeyboardEvent) {
      if (evento.key === 'Escape') {
        setMenuAberto(false)
        return
      }
      if (evento.key !== 'Tab' || !sidebar) return
      const itens = Array.from(
        sidebar.querySelectorAll<HTMLElement>(
          'button, [href], input, [tabindex]:not([tabindex="-1"])',
        ),
      ).filter((el) => !el.hasAttribute('disabled') && el.offsetParent !== null)
      if (itens.length === 0) return
      const primeiro = itens[0]
      const ultimo = itens[itens.length - 1]
      if (evento.shiftKey && document.activeElement === primeiro) {
        evento.preventDefault()
        ultimo.focus()
      } else if (!evento.shiftKey && document.activeElement === ultimo) {
        evento.preventDefault()
        primeiro.focus()
      }
    }

    document.addEventListener('keydown', aoTeclar)
    const conteudo = contentRef.current
    const overflowBody = document.body.style.overflow
    const overflowConteudo = conteudo?.style.overflow ?? ''
    document.body.style.overflow = 'hidden'
    if (conteudo) conteudo.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', aoTeclar)
      document.body.style.overflow = overflowBody
      if (conteudo) conteudo.style.overflow = overflowConteudo
      anterior?.focus?.()
    }
  }, [menuAberto])

  // Atualiza posição do bloco ativo deslizante na barra lateral (inclusive após carga de fonte e resize)
  useLayoutEffect(() => {
    function medir() {
      const btn = navBtnRefs.current[section]
      if (!btn) return
      setIndicator({
        y: btn.offsetTop,
        h: btn.offsetHeight,
        ready: true,
      })
    }

    medir()
    window.addEventListener('resize', medir)
    void document.fonts?.ready.then(medir)
    return () => {
      window.removeEventListener('resize', medir)
    }
  }, [section, visibleNav.length])

  // Atalho global Ctrl+K / Cmd+K para focar a busca
  useEffect(() => {
    function onGlobalKey(evento: KeyboardEvent) {
      if ((evento.ctrlKey || evento.metaKey) && evento.key.toLowerCase() === 'k') {
        evento.preventDefault()
        // No mobile a barra está oculta: abre o modal de busca.
        if (window.matchMedia('(max-width: 900px)').matches) {
          setBuscaMobileAberta(true)
          return
        }
        buscaInputRef.current?.focus()
        buscaInputRef.current?.select()
      }
    }
    document.addEventListener('keydown', onGlobalKey)
    return () => document.removeEventListener('keydown', onGlobalKey)
  }, [])

  /** Abre o modal de perfil com os dados atuais. */
  function abrirPerfil() {
    setPerfilNome(usuario.nome_completo)
    setPerfilCargo(usuario.cargo ?? '')
    setErroPerfil(null)
    setSenhaAtual('')
    setNovaSenha('')
    setConfirmarSenha('')
    setErroSenha(null)
    setSucessoSenha(null)
    setPerfilAberto(true)
  }

  /** Salva nome e cargo do próprio usuário. */
  async function salvarPerfil(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = perfilNome.trim()

    if (nomeLimpo.length < 2) {
      setErroPerfil('Informe seu nome completo.')
      return
    }

    setSalvandoPerfil(true)
    setErroPerfil(null)

    try {
      const atualizado = await api.usuarios.updateMe({
        nome_completo: nomeLimpo,
        cargo: perfilCargo.trim() || null,
      })
      onUsuarioAtualizado(atualizado)
      setPerfilAberto(false)
    } catch (falha) {
      setErroPerfil(
        falha instanceof Error ? falha.message : 'Não foi possível salvar o perfil.',
      )
    } finally {
      setSalvandoPerfil(false)
    }
  }

  /** Altera a senha do usuário autenticado. */
  async function alterarSenha(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setErroSenha(null)
    setSucessoSenha(null)

    if (!senhaAtual) {
      setErroSenha('Informe a senha atual.')
      return
    }

    if (novaSenha.length < 8 || !/[a-zA-Z]/.test(novaSenha) || !/\d/.test(novaSenha)) {
      setErroSenha('A nova senha deve ter ao menos 8 caracteres, com letras e números.')
      return
    }

    if (novaSenha !== confirmarSenha) {
      setErroSenha('A confirmação não corresponde à nova senha.')
      return
    }

    setAlterandoSenha(true)

    try {
      await api.auth.alterarSenha(senhaAtual, novaSenha)
      setSenhaAtual('')
      setNovaSenha('')
      setConfirmarSenha('')
      setSucessoSenha('Senha alterada com sucesso. Faça login novamente.')
      // O backend invalida os tokens antigos ao trocar a senha: encerra a sessão.
      window.setTimeout(() => onLogout(), 1200)
    } catch (falha) {
      setErroSenha(
        falha instanceof Error ? falha.message : 'Não foi possível alterar a senha.',
      )
    } finally {
      setAlterandoSenha(false)
    }
  }

  /** Troca de senha obrigatória antes de continuar no sistema. */
  async function salvarSenhaObrigatoria(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setObErro(null)

    if (!obSenhaAtual) {
      setObErro('Informe a senha atual.')
      return
    }
    if (obNovaSenha.length < 8 || !/[a-zA-Z]/.test(obNovaSenha) || !/\d/.test(obNovaSenha)) {
      setObErro('A nova senha deve ter ao menos 8 caracteres, com letras e números.')
      return
    }
    if (obNovaSenha !== obConfirmar) {
      setObErro('A confirmação não corresponde à nova senha.')
      return
    }

    setObSalvando(true)
    try {
      await api.auth.alterarSenha(obSenhaAtual, obNovaSenha)
      // A troca revoga os tokens atuais: volta para o login.
      onLogout()
    } catch (falha) {
      setObErro(
        falha instanceof Error ? falha.message : 'Não foi possível alterar a senha.',
      )
    } finally {
      setObSalvando(false)
    }
  }

  const naoLidas = notificacoesNaoLidas

  // Fecha os popovers ao clicar fora ou pressionar Escape.
  useEffect(() => {
    function aoClicar(evento: MouseEvent) {
      const alvo = evento.target as Node
      if (buscaRef.current && !buscaRef.current.contains(alvo)) setBuscaAberta(false)
      if (notificacoesRef.current && !notificacoesRef.current.contains(alvo)) {
        setNotificacoesAbertas(false)
      }
    }

    function aoPressionar(evento: KeyboardEvent) {
      if (evento.key === 'Escape') {
        setBuscaAberta(false)
        setNotificacoesAbertas(false)
        setMenuAberto(false)
      }
    }

    document.addEventListener('mousedown', aoClicar)
    document.addEventListener('keydown', aoPressionar)
    return () => {
      document.removeEventListener('mousedown', aoClicar)
      document.removeEventListener('keydown', aoPressionar)
    }
  }, [])

  // Mantém a seção ativa sincronizada com o hash da URL (deep-link + botão voltar).
  useEffect(() => {
    function aoMudarHash() {
      const destino = secaoDoHash() ?? 'home'
      // Respeita RBAC por módulo.
      if (!podeAcessarModulo(usuario, destino)) {
        window.history.replaceState(null, '', '#/home')
        setSection('home')
        return
      }
      setSection(destino)
      contentRef.current?.scrollTo(0, 0)
    }

    aoMudarHash()
    window.addEventListener('hashchange', aoMudarHash)
    return () => window.removeEventListener('hashchange', aoMudarHash)
  }, [usuario])

  // Carrega as notificações do usuário ao montar e atualiza periodicamente.
  useEffect(() => {
    let ativo = true

    async function carregar(silencioso = false) {
      if (!silencioso) setCarregandoNotificacoes(true)
      try {
        const [pagina, contador] = await Promise.all([
          api.notificacoes.minhas({ limit: 10 }),
          api.notificacoes.contador(),
        ])
        if (ativo) {
          setNotificacoes(pagina.items)
          setNotificacoesNaoLidas(contador.nao_lidas)
        }
      } catch {
        // Falha silenciosa: o sino simplesmente fica sem itens.
      } finally {
        if (ativo && !silencioso) setCarregandoNotificacoes(false)
      }
    }

    void carregar()

    // Polling leve (45s) e atualização ao voltar para a aba.
    const timer = window.setInterval(() => void carregar(true), 45_000)
    function aoVoltar() {
      if (document.visibilityState === 'visible') void carregar(true)
    }
    document.addEventListener('visibilitychange', aoVoltar)

    return () => {
      ativo = false
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', aoVoltar)
    }
  }, [])

  // Busca com debounce para não disparar uma requisição a cada tecla.
  useEffect(() => {
    const limpo = termo.trim()
    // A API exige ao menos 2 caracteres na busca; abaixo disso não há requisição.
    if (limpo.length < 2) return

    let cancelado = false
    const timer = window.setTimeout(async () => {
      setBuscando(true)
      setErroBusca(null)
      setBuscaAberta(true)

      try {
        const resposta = await api.busca(limpo)
        if (!cancelado) setResultados(resposta.resultados)
      } catch {
        if (!cancelado) {
          setResultados([])
          setErroBusca('Não foi possível realizar a busca.')
        }
      } finally {
        if (!cancelado) setBuscando(false)
      }
    }, 350)

    return () => {
      cancelado = true
      window.clearTimeout(timer)
    }
  }, [termo])

  function irPara(destino: Section) {
    setSection(destino)
    if (window.location.hash !== `#/${destino}`) {
      window.history.pushState(null, '', `#/${destino}`)
    }
    setMenuAberto(false)
    // Cada módulo começa do topo: sem herdar o scroll do anterior.
    contentRef.current?.scrollTo(0, 0)
  }

  /** Inicia o arraste do bottom sheet pelo puxador. */
  function iniciarArraste(evento: ReactPointerEvent<HTMLDivElement>) {
    evento.currentTarget.setPointerCapture(evento.pointerId)
    arrasteRef.current = { inicioY: evento.clientY, deslocamento: 0, ativo: true }
  }

  /** Move o sheet junto com o dedo (apenas para baixo). */
  function moverArraste(evento: ReactPointerEvent<HTMLDivElement>) {
    const arraste = arrasteRef.current
    const sidebar = asideRef.current
    if (!arraste?.ativo || !sidebar) return
    const deslocamento = Math.max(0, evento.clientY - arraste.inicioY)
    arraste.deslocamento = deslocamento
    sidebar.style.transition = 'none'
    sidebar.style.transform = `translateY(${deslocamento}px)`
  }

  /** Fecha o sheet ao soltar o puxador arrastado o suficiente. */
  function terminarArraste() {
    const arraste = arrasteRef.current
    if (!arraste?.ativo) return
    arraste.ativo = false
    const sidebar = asideRef.current
    if (sidebar) {
      sidebar.style.transition = ''
      sidebar.style.transform = ''
    }
    if (arraste.deslocamento > 80) setMenuAberto(false)
    arrasteRef.current = null
  }

  /** Impede o recarregamento da página ao submeter a busca. */
  function submeterBusca(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (termo.trim()) setBuscaAberta(true)
  }

  /** Navega para a seção correspondente ao resultado da busca. */
  function abrirResultado(resultado: ResultadoBusca) {
    const destino = secaoDoResultado(resultado.tipo)
    if (destino) {
      irPara(destino)
      // Já no painel: remonta para recarregar os dados.
      if (destino === 'home' && section === 'home') {
        setDashboardVersao((valor) => valor + 1)
      }
    }
    setBuscaAberta(false)
    setBuscaMobileAberta(false)
    setTermo('')
    setResultados([])
  }

  /** Atualiza o termo e limpa os estados quando a busca fica curta demais. */
  function alterarTermo(valor: string) {
    setTermo(valor)
    const limpo = valor.trim()
    if (limpo.length < 2) {
      setResultados([])
      setBuscaAberta(false)
      setErroBusca(null)
      setBuscando(false)
    }
  }

  /** Lista de resultados compartilhada entre a barra (desktop) e o modal (mobile). */
  function listaResultadosBusca() {
    return (
      <>
        {buscando && (
          <div className="search-status">
            <span className="spinner" /> Buscando...
          </div>
        )}
        {!buscando && erroBusca && <div className="search-status">{erroBusca}</div>}
        {!buscando && !erroBusca && buscaAberta && resultados.length === 0 && (
          <div className="search-status">Nenhum resultado encontrado.</div>
        )}
        {!buscando &&
          resultados.map((resultado) => (
            <button
              type="button"
              className="search-result"
              key={`${resultado.tipo}-${resultado.id}`}
              onClick={() => abrirResultado(resultado)}
              role="option"
            >
              <span className="search-result-type">{resultado.tipo}</span>
              <span className="search-result-body">
                <strong>{resultado.titulo}</strong>
                {resultado.descricao && <span>{resultado.descricao}</span>}
              </span>
            </button>
          ))}
      </>
    )
  }

  /** Marca uma notificação como lida e navega para o link, se houver. */
  async function abrirNotificacao(notificacao: Notificacao) {
    if (!notificacao.lida) {
      try {
        await api.notificacoes.ler(notificacao.id)
        setNotificacoes((itens) =>
          itens.map((item) =>
            item.id === notificacao.id ? { ...item, lida: true } : item,
          ),
        )
        setNotificacoesNaoLidas((valor) => Math.max(0, valor - 1))
      } catch {
        // Mesmo se falhar, permitimos a navegação.
      }
    }

    const destino = secaoDoLink(notificacao.link)
    if (destino) irPara(destino)
    setNotificacoesAbertas(false)
  }

  /** Marca todas as notificações como lidas. */
  async function marcarTodasComoLidas() {
    try {
      await api.notificacoes.lerTodas()
      setNotificacoes((itens) => itens.map((item) => ({ ...item, lida: true })))
      setNotificacoesNaoLidas(0)
    } catch {
      // Mantém o estado atual em caso de falha.
    }
  }

  /** Remove uma notificação da lista. */
  async function excluirNotificacao(id: number) {
    try {
      const removida = notificacoes.find((item) => item.id === id)
      await api.notificacoes.remove(id)
      setNotificacoes((itens) => itens.filter((item) => item.id !== id))
      if (removida && !removida.lida) {
        setNotificacoesNaoLidas((valor) => Math.max(0, valor - 1))
      }
    } catch {
      // Mantém o item se a exclusão falhar.
    }
  }

  return (
    <div className="shell">
      <a className="skip-link" href="#conteudo">
        Pular para o conteúdo
      </a>

      {menuAberto && (
        <div
          className="sidebar-backdrop"
          onClick={() => setMenuAberto(false)}
          aria-hidden="true"
        />
      )}

      <aside
        ref={asideRef}
        className={`sidebar${menuAberto ? ' open' : ''}`}
        role={menuAberto ? 'dialog' : undefined}
        aria-modal={menuAberto || undefined}
        aria-label={menuAberto ? 'Menu de navegação' : undefined}
      >
        {/* Puxador do bottom sheet (visível só no mobile): arrastar para baixo fecha. */}
        <div
          className="sheet-handle"
          aria-hidden="true"
          onPointerDown={iniciarArraste}
          onPointerMove={moverArraste}
          onPointerUp={terminarArraste}
          onPointerCancel={terminarArraste}
        />
        {/* Fechamento explícito do sheet no mobile. */}
        <button
          type="button"
          className="icon-btn sm sheet-close"
          aria-label="Fechar menu"
          onClick={() => setMenuAberto(false)}
        >
          <IconX size={15} />
        </button>

        <div className="sidebar-brand">
          <div className="logo-mark" aria-hidden="true">
            <BrandMark size={62} />
          </div>
          <div className="logo-text">
            <strong>Librarium</strong>
            <span>Focus Solutions</span>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Navegação principal">
          <p className="sidebar-label">Módulos</p>
          <div className="sidebar-nav-list" ref={navListRef}>
            <div
              className={`nav-indicator${indicator.ready ? ' ready' : ''}`}
              aria-hidden="true"
              style={{
                transform: `translateY(${indicator.y}px)`,
                height: `${indicator.h}px`,
              }}
            />
            {visibleNav.map((item) => {
              const Icone = item.icon
              const ativo = section === item.id
              return (
                <button
                  key={item.id}
                  ref={(el) => {
                    navBtnRefs.current[item.id] = el
                  }}
                  type="button"
                  className={`nav-item${ativo ? ' active' : ''}`}
                  aria-current={ativo ? 'page' : undefined}
                  onClick={() => irPara(item.id)}
                >
                  <Icone size={15} />
                  <span>{item.label}</span>
                </button>
              )
            })}
          </div>
        </nav>

        <div className="sidebar-foot">
          <button
            type="button"
            className="sidebar-user"
            title="Editar meu perfil"
            onClick={abrirPerfil}
          >
            <span className="sidebar-avatar" aria-hidden="true">
              {inicial}
            </span>
            <span className="sidebar-user-info">
              <strong>{usuario.nome_completo}</strong>
              <span>{usuario.perfil === 'ADMIN' ? 'Administrador' : 'Membro'} · {labelTipoAcesso(usuario.tipo_acesso)}</span>
            </span>
          </button>
          <button type="button" className="logout-btn" onClick={onLogout}>
            <IconLogout size={16} />
            <span>Sair</span>
          </button>
        </div>
      </aside>

      <div className="shell-main">
        <header className={`topbar${section === 'home' ? ' topbar-home' : ''}`}>
          <div className="topbar-left">
            <button
              type="button"
              className="mobile-menu-btn"
              aria-label="Abrir navegação"
              aria-expanded={menuAberto}
              onClick={() => setMenuAberto((v) => !v)}
            >
              <BrandMark size={44} />
            </button>

            {section !== 'home' && (
              <div className="topbar-title">
                <h1>{meta[section].title}</h1>
                <p>{meta[section].subtitle}</p>
              </div>
            )}
          </div>

          <div className="topbar-actions">
            <button
              type="button"
              className="icon-btn search-mobile-btn"
              aria-label="Abrir busca"
              onClick={() => {
                setBuscaMobileAberta(true)
                if (termo.trim().length >= 2) setBuscaAberta(true)
              }}
            >
              <IconSearch size={17} />
            </button>

            <div className="search-wrapper" ref={buscaRef}>
              <form className="search-bar" onSubmit={submeterBusca}>
                <IconSearch size={16} />
                <input
                  ref={buscaInputRef}
                  type="search"
                  placeholder={meta[section].placeholder}
                  value={termo}
                  onChange={(evento) => alterarTermo(evento.target.value)}
                  onFocus={() => {
                    if (termo.trim().length >= 2) setBuscaAberta(true)
                  }}
                  aria-label="Busca global"
                  maxLength={100}
                />
                <kbd>Ctrl K</kbd>
              </form>

              {buscaAberta && (
                <div className="search-results" role="listbox">
                  {listaResultadosBusca()}
                </div>
              )}
            </div>

            <div className="notifications-wrapper" ref={notificacoesRef}>
              <button
                type="button"
                className="icon-btn"
                aria-label="Notificações"
                aria-expanded={notificacoesAbertas}
                onClick={() => setNotificacoesAbertas((valor) => !valor)}
              >
                <IconBell size={18} />
                {naoLidas > 0 && <i className="icon-btn-dot" />}
              </button>

              {notificacoesAbertas && (
                <div className="notifications-pop">
                  <div className="notifications-head">
                    <div>
                      <strong>Notificações</strong>
                      <span className="muted">{naoLidas} não lida(s)</span>
                    </div>
                    {naoLidas > 0 && (
                      <button type="button" className="link" onClick={marcarTodasComoLidas}>
                        <IconCheck size={14} /> Marcar todas
                      </button>
                    )}
                  </div>

                  <div className="notifications-list">
                    {carregandoNotificacoes && (
                      <div className="search-status">
                        <span className="spinner" /> Carregando...
                      </div>
                    )}
                    {!carregandoNotificacoes && notificacoes.length === 0 && (
                      <div className="search-status">Nenhuma notificação.</div>
                    )}
                    {!carregandoNotificacoes &&
                      notificacoes.map((notificacao) => (
                        <div
                          className={`notification-item${notificacao.lida ? '' : ' unread'}`}
                          key={notificacao.id}
                        >
                          <button
                            type="button"
                            className="notification-body"
                            onClick={() => abrirNotificacao(notificacao)}
                          >
                            <strong>{notificacao.titulo}</strong>
                            <span>{notificacao.mensagem}</span>
                            <em>{dataCurta(notificacao.data_criacao)}</em>
                          </button>
                          <button
                            type="button"
                            className="icon-btn sm danger"
                            aria-label="Excluir notificação"
                            onClick={() => excluirNotificacao(notificacao.id)}
                          >
                            <IconTrash size={14} />
                          </button>
                        </div>
                      ))}
                  </div>

                  <div className="notifications-foot">
                    <button
                      type="button"
                      className="link"
                      onClick={() => {
                        setNotificacoesAbertas(false)
                        if (section === 'home') {
                          setDashboardVersao((valor) => valor + 1)
                        } else {
                          irPara('home')
                        }
                      }}
                    >
                      <IconRefresh size={14} /> Ir ao painel
                    </button>
                    <button
                      type="button"
                      className="icon-btn sm"
                      aria-label="Fechar notificações"
                      onClick={() => setNotificacoesAbertas(false)}
                    >
                      <IconX size={14} />
                    </button>
                  </div>
                </div>
              )}
            </div>

            <ThemePicker />
          </div>
        </header>

        <main className="content" id="conteudo" tabIndex={-1} ref={contentRef}>
          {/* key={section} remonta o boundary ao trocar de módulo, limpando erros antigos. */}
          <ErrorBoundary key={section}>
            {section === 'home' && (
              <Dashboard
                key={dashboardVersao}
                usuario={usuario}
                onNavigate={irPara}
              />
            )}
            {section === 'files' && <Librarium usuario={usuario} />}
            {section === 'calendar' && <CalendarView usuario={usuario} />}
            {section === 'empresas' && <Empresas />}
            {section === 'assinatura' && <Assinatura usuario={usuario} />}
            {section === 'mensalidades' && <Mensalidades usuario={usuario} />}
            {section === 'backlogs' && <Backlogs usuario={usuario} />}
            {section === 'chatbots' && <Chatbots usuario={usuario} />}
            {section === 'notebooks' && <Notebooks usuario={usuario} />}
            {section === 'team' && <Team usuario={usuario} />}
            {section === 'audit' && <AuditView />}
          </ErrorBoundary>
        </main>
      </div>

      {buscaMobileAberta && (
        <Modal titulo="Buscar" onClose={() => setBuscaMobileAberta(false)}>
          <div className="busca-mobile">
            <form className="search-bar sm" onSubmit={submeterBusca}>
              <IconSearch size={16} />
              <input
                type="search"
                placeholder={meta[section].placeholder}
                value={termo}
                onChange={(evento) => alterarTermo(evento.target.value)}
                aria-label="Busca global"
                maxLength={100}
              />
            </form>

            {termo.trim().length >= 2 ? (
              <div className="search-results modal" role="listbox">
                {listaResultadosBusca()}
              </div>
            ) : (
              <div className="search-status">Digite ao menos 2 caracteres para buscar.</div>
            )}
          </div>
        </Modal>
      )}

      {perfilAberto && (
        <Modal titulo="Meu perfil" onClose={() => setPerfilAberto(false)}>
          <form className="form-grid" onSubmit={salvarPerfil}>
            <label className="field">
              <span>Nome completo</span>
              <input
                type="text"
                value={perfilNome}
                onChange={(evento) => setPerfilNome(evento.target.value)}
                placeholder="Seu nome"
                maxLength={150}
              />
            </label>

            <label className="field">
              <span>Cargo</span>
              <input
                type="text"
                value={perfilCargo}
                onChange={(evento) => setPerfilCargo(evento.target.value)}
                placeholder="Opcional"
                maxLength={100}
              />
            </label>

            <label className="field">
              <span>E-mail</span>
              <input type="email" value={usuario.email} disabled />
            </label>

            <label className="field">
              <span>Perfil de acesso</span>
              <input
                type="text"
                value={(usuario.perfil === 'ADMIN' ? 'Administrador' : 'Membro') + ' · ' + labelTipoAcesso(usuario.tipo_acesso)}
                disabled
              />
            </label>

            {erroPerfil && <div className="form-error">{erroPerfil}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setPerfilAberto(false)}
              >
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvandoPerfil}>
                {salvandoPerfil ? 'Salvando...' : 'Salvar alterações'}
              </button>
            </div>
          </form>

          <div className="form-divider">
            <span>Alterar senha</span>
          </div>

          <form className="form-grid" onSubmit={alterarSenha}>
            <label className="field">
              <span>Senha atual</span>
              <input
                type="password"
                value={senhaAtual}
                onChange={(evento) => setSenhaAtual(evento.target.value)}
                placeholder="Sua senha atual"
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Nova senha</span>
                <input
                  type="password"
                  value={novaSenha}
                  onChange={(evento) => setNovaSenha(evento.target.value)}
                  placeholder="Mínimo 8 caracteres"
                  maxLength={128}
                />
              </label>

              <label className="field">
                <span>Confirmar nova senha</span>
                <input
                  type="password"
                  value={confirmarSenha}
                  onChange={(evento) => setConfirmarSenha(evento.target.value)}
                  placeholder="Repita a nova senha"
                />
              </label>
            </div>

            {erroSenha && <div className="form-error">{erroSenha}</div>}
            {sucessoSenha && <div className="form-success">{sucessoSenha}</div>}

            <div className="form-actions">
              <button
                type="submit"
                className="btn-primary"
                disabled={alterandoSenha}
              >
                {alterandoSenha ? 'Alterando...' : 'Alterar senha'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {usuario.deve_trocar_senha && (
        <Modal titulo="Defina sua nova senha" onClose={() => {}} fechavel={false}>
          <form className="form-grid" onSubmit={salvarSenhaObrigatoria}>
            <p className="muted">
              Por segurança, troque a senha antes de continuar usando o sistema.
            </p>

            <label className="field">
              <span>Senha atual</span>
              <input
                type="password"
                value={obSenhaAtual}
                onChange={(evento) => setObSenhaAtual(evento.target.value)}
                placeholder="Sua senha atual"
                autoComplete="current-password"
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Nova senha</span>
                <input
                  type="password"
                  value={obNovaSenha}
                  onChange={(evento) => setObNovaSenha(evento.target.value)}
                  placeholder="Mínimo 8 caracteres"
                  autoComplete="new-password"
                  maxLength={128}
                />
              </label>

              <label className="field">
                <span>Confirmar nova senha</span>
                <input
                  type="password"
                  value={obConfirmar}
                  onChange={(evento) => setObConfirmar(evento.target.value)}
                  placeholder="Repita a nova senha"
                  autoComplete="new-password"
                />
              </label>
            </div>

            {obErro && <div className="form-error">{obErro}</div>}

            <div className="form-actions">
              <button type="submit" className="btn-primary" disabled={obSalvando}>
                {obSalvando ? 'Salvando...' : 'Salvar nova senha'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {!usuario.empresa_id && !usuario.deve_trocar_senha && (
        <EmpresaPicker
          usuario={usuario}
          onVinculado={onUsuarioAtualizado}
          onLogout={onLogout}
        />
      )}

      {usuario.empresa_id && !usuario.onboarding_concluido && !usuario.deve_trocar_senha && (
        <Treinamento usuario={usuario} onConcluir={onUsuarioAtualizado} />
      )}

      <Toast />
    </div>
  )
}
