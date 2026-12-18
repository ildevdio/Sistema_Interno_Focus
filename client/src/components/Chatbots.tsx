import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type {
  Auditoria,
  CanalMensagem,
  ChatMensagem,
  Chatbot,
  ChatbotVersao,
  ExecucaoAvaliacao,
  ExecucaoAvaliacaoResumo,
  ProvedorIA,
  StatusChatbot,
  TestCenario,
  TestSuite,
  Usuario,
} from '../api/types'
import Modal from './Modal'
import ConfirmModal from './ConfirmModal'
import Skeleton from './Skeleton'
import {
  GeoAudit,
  IconBot,
  IconChevronRight,
  IconDots,
  IconPlus,
  IconRefresh,
  IconSend,
  IconTrash,
} from './icons'

interface ChatbotsProps {
  /** Usuário autenticado, usado no avatar das mensagens e permissões. */
  usuario: Usuario
}

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/** Rótulo amigável do status do bot. */
function rotuloStatus(status: StatusChatbot): string {
  switch (status) {
    case 'ACTIVE':
      return 'Ativo'
    case 'ONLINE':
      return 'Online'
    case 'IDLE':
      return 'Ocioso'
    default:
      return 'Offline'
  }
}

/** Classe da pill de acordo com o status. */
function classeStatus(status: StatusChatbot): string {
  switch (status) {
    case 'ACTIVE':
      return 'violet'
    case 'ONLINE':
      return 'green'
    case 'IDLE':
      return 'amber'
    default:
      return 'red'
  }
}

/** Rótulo amigável do provedor de IA. */
function rotuloProvedor(provedor: ProvedorIA): string {
  return provedor === 'openai_compativel' ? 'API real' : 'Simulado'
}

/** Formata a data de criação de um bot. */
function formatarData(iso: string): string {
  return new Date(iso).toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

/** Resume a configuração congelada em uma versão para exibição. */
function resumoVersao(config: Record<string, unknown>): string {
  const modelo = String(config.modelo ?? '—')
  const provedor = String(config.provedor ?? 'simulado')
  const temperatura = config.temperatura == null ? '—' : String(config.temperatura)
  const temPrompt =
    typeof config.system_prompt === 'string' && config.system_prompt.trim().length > 0
  return `${modelo} · ${provedor} · temp ${temperatura} · ${temPrompt ? 'com prompt' : 'sem prompt'}`
}

/** Quebra uma lista separada por vírgulas em termos limpos. */
function termos(texto: string): string[] {
  return texto
    .split(',')
    .map((termo) => termo.trim())
    .filter(Boolean)
}

/** Formata os detalhes JSON da auditoria em uma linha legível. */
function formatarDetalhes(detalhes: string | null): string {
  if (!detalhes) return '—'
  try {
    const objeto = JSON.parse(detalhes) as Record<string, unknown>
    return Object.entries(objeto)
      .map(([chave, valor]) =>
        `${chave}: ${
          typeof valor === 'object' && valor !== null ? JSON.stringify(valor) : String(valor)
        }`,
      )
      .join(' · ')
  } catch {
    return detalhes
  }
}

export default function Chatbots({ usuario }: ChatbotsProps) {
  const [bots, setBots] = useState<Chatbot[]>([])
  const [selecionadoId, setSelecionadoId] = useState<number | null>(null)
  const [mensagens, setMensagens] = useState<ChatMensagem[]>([])
  const [carregandoBots, setCarregandoBots] = useState(true)
  const [carregandoMensagens, setCarregandoMensagens] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)
  // Canal da conversa: produção (histórico real) ou playground (teste efêmero).
  const [canal, setCanal] = useState<CanalMensagem>('PRODUCAO')

  const [input, setInput] = useState('')
  const [pensando, setPensando] = useState(false)
  const corpoRef = useRef<HTMLDivElement>(null)
  const idTemporarioRef = useRef(-1)
  const selecionadoIdRef = useRef<number | null>(null)

  // Formulário de criação/edição de bot
  const [modalBot, setModalBot] = useState(false)
  const [editando, setEditando] = useState<Chatbot | null>(null)
  const [nome, setNome] = useState('')
  const [descricao, setDescricao] = useState('')
  const [versaoBot, setVersaoBot] = useState('v1.0')
  const [modelo, setModelo] = useState('gpt-4o')
  const [provedor, setProvedor] = useState<ProvedorIA>('simulado')
  const [systemPrompt, setSystemPrompt] = useState('')
  const [temperatura, setTemperatura] = useState('0.7')
  const [topP, setTopP] = useState('1')
  const [maxTokens, setMaxTokens] = useState('512')
  const [status, setStatus] = useState<StatusChatbot>('OFFLINE')
  const [salvando, setSalvando] = useState(false)
  const [erroFormulario, setErroFormulario] = useState<string | null>(null)

  // Confirmação de exclusão de chatbot (substitui o window.confirm)
  const [botExcluindo, setBotExcluindo] = useState<Chatbot | null>(null)
  const [confirmarLimpeza, setConfirmarLimpeza] = useState(false)

  // Modal de versões de configuração
  const [modalVersoes, setModalVersoes] = useState(false)
  const [versoes, setVersoes] = useState<ChatbotVersao[]>([])
  const [erroVersoes, setErroVersoes] = useState<string | null>(null)

  // Modal de atividade (trilha de auditoria do bot)
  const [modalAtividade, setModalAtividade] = useState(false)
  const [atividades, setAtividades] = useState<Auditoria[]>([])
  const [carregandoAtividade, setCarregandoAtividade] = useState(false)
  const [erroAtividade, setErroAtividade] = useState<string | null>(null)

  // Modal de avaliação (suítes de teste)
  const [modalAvaliacao, setModalAvaliacao] = useState(false)
  const [suites, setSuites] = useState<TestSuite[]>([])
  const [suiteSelecionadaId, setSuiteSelecionadaId] = useState<number | null>(null)
  const [cenarios, setCenarios] = useState<TestCenario[]>([])
  const [execucoes, setExecucoes] = useState<ExecucaoAvaliacaoResumo[]>([])
  const [execucao, setExecucao] = useState<ExecucaoAvaliacao | null>(null)
  const [executando, setExecutando] = useState(false)
  const [erroAvaliacao, setErroAvaliacao] = useState<string | null>(null)
  const [novaSuite, setNovaSuite] = useState('')
  const [cenarioNome, setCenarioNome] = useState('')
  const [cenarioEntrada, setCenarioEntrada] = useState('')
  const [cenarioContem, setCenarioContem] = useState('')
  const [cenarioNaoContem, setCenarioNaoContem] = useState('')
  const [cenarioMinimo, setCenarioMinimo] = useState('')

  // Paginação (skip/limit)
  const LIMITE = 10
  const [pagina, setPagina] = useState(1)
  const [total, setTotal] = useState(0)

  const ehAdmin = usuario.perfil === 'ADMIN'
  const selecionado = bots.find((bot) => bot.id === selecionadoId) ?? null

  useEffect(() => {
    selecionadoIdRef.current = selecionadoId
  }, [selecionadoId])

  // Carrega a lista de bots (paginada).
  useEffect(() => {
    let ativo = true

    async function carregarBots() {
      setCarregandoBots(true)
      setErro(null)

      try {
        const paginaAtual = await api.chatbots.list({
          skip: (pagina - 1) * LIMITE,
          limit: LIMITE,
        })
        if (!ativo) return

        setBots(paginaAtual.items)
        setTotal(paginaAtual.total)
        setSelecionadoId((atual) => {
          if (atual && paginaAtual.items.some((bot) => bot.id === atual)) return atual
          return paginaAtual.items[0]?.id ?? null
        })
      } catch (falha) {
        if (ativo) setErro(mensagemDeErro(falha, 'Não foi possível carregar os chatbots.'))
      } finally {
        if (ativo) setCarregandoBots(false)
      }
    }

    void carregarBots()
    return () => {
      ativo = false
    }
  }, [versao, pagina])

  // Carrega o histórico do bot selecionado no canal atual.
  useEffect(() => {
    if (!selecionadoId) return

    let ativo = true

    async function carregarMensagens() {
      setCarregandoMensagens(true)
      setMensagens([])

      try {
        const paginaAtual = await api.chatbots.mensagens(selecionadoId as number, {
          limit: 200,
          canal,
        })
        if (ativo) setMensagens(paginaAtual.items)
      } catch (falha) {
        if (ativo) {
          setErro(mensagemDeErro(falha, 'Não foi possível carregar as mensagens.'))
        }
      } finally {
        if (ativo) setCarregandoMensagens(false)
      }
    }

    void carregarMensagens()
    return () => {
      ativo = false
    }
  }, [selecionadoId, canal])

  // Mantém a conversa rolada para a última mensagem.
  useEffect(() => {
    if (corpoRef.current) {
      corpoRef.current.scrollTop = corpoRef.current.scrollHeight
    }
  }, [mensagens, pensando])

  /** Envia a mensagem digitada para o bot selecionado. */
  async function enviar(texto: string) {
    const limpo = texto.trim()
    if (!limpo || !selecionado || pensando || selecionado.status === 'OFFLINE') return

    const chatbotDestinoId = selecionado.id
    const canalDestino = canal
    const idTemporario = idTemporarioRef.current
    idTemporarioRef.current -= 1
    const mensagemTemporaria: ChatMensagem = {
      id: idTemporario,
      chatbot_id: chatbotDestinoId,
      usuario_id: usuario.id,
      usuario_nome: usuario.nome_completo,
      papel: 'USER',
      conteudo: limpo,
      canal: canalDestino,
      avaliacao: null,
      latencia_ms: null,
      tokens_usados: null,
      criado_em: new Date().toISOString(),
    }

    setInput('')
    setMensagens((atuais) => [...atuais, mensagemTemporaria])
    setPensando(true)
    setErro(null)

    try {
      const resposta = await api.chatbots.enviar(chatbotDestinoId, limpo, canalDestino)
      if (selecionadoIdRef.current === chatbotDestinoId) {
        setMensagens((atuais) => [
          ...atuais.filter((mensagem) => mensagem.id !== idTemporario),
          resposta.mensagem_usuario,
          resposta.resposta,
        ])
      }
    } catch (falha) {
      if (selecionadoIdRef.current === chatbotDestinoId) {
        setMensagens((atuais) =>
          atuais.filter((mensagem) => mensagem.id !== idTemporario),
        )
        setErro(mensagemDeErro(falha, 'Não foi possível enviar a mensagem.'))
      }
    } finally {
      setPensando(false)
    }
  }

  /** Submete o composer. */
  function enviarFormulario(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    void enviar(input)
  }

  /** Avalia (ou limpa a avaliação) de uma resposta do assistente. */
  async function avaliar(mensagem: ChatMensagem, nota: -1 | 0 | 1) {
    if (mensagem.id <= 0) return
    const nova = mensagem.avaliacao === nota ? null : nota
    try {
      const atualizada = await api.chatbots.avaliarMensagem(mensagem.id, nova)
      setMensagens((atuais) =>
        atuais.map((item) => (item.id === atualizada.id ? atualizada : item)),
      )
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível avaliar a mensagem.'))
    }
  }

  /** Limpa o canal atual (com confirmação para o histórico de produção). */
  async function limparConversa() {
    if (!selecionado) return
    try {
      await api.chatbots.limpar(selecionado.id, canal)
      setMensagens([])
      setConfirmarLimpeza(false)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível limpar a conversa.'))
      setConfirmarLimpeza(false)
    }
  }

  /** Abre o modal de criação de bot. */
  function abrirNovoBot() {
    setEditando(null)
    setNome('')
    setDescricao('')
    setVersaoBot('v1.0')
    setModelo('gpt-4o')
    setProvedor('simulado')
    setSystemPrompt('')
    setTemperatura('0.7')
    setTopP('1')
    setMaxTokens('512')
    setStatus('OFFLINE')
    setErroFormulario(null)
    setModalBot(true)
  }

  /** Abre o modal de edição do bot selecionado. */
  function abrirEdicaoBot(bot: Chatbot) {
    if (!ehAdmin) return

    setEditando(bot)
    setNome(bot.nome)
    setDescricao(bot.descricao ?? '')
    setVersaoBot(bot.versao)
    setModelo(bot.modelo)
    setProvedor(bot.provedor)
    setSystemPrompt(bot.system_prompt ?? '')
    setTemperatura(String(bot.temperatura))
    setTopP(String(bot.top_p))
    setMaxTokens(String(bot.max_tokens))
    setStatus(bot.status)
    setErroFormulario(null)
    setModalBot(true)
  }

  /** Cria ou atualiza um bot. */
  async function salvarBot(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = nome.trim()

    if (!nomeLimpo) {
      setErroFormulario('Informe o nome do bot.')
      return
    }

    const payload = {
      nome: nomeLimpo,
      descricao: descricao.trim() || null,
      versao: versaoBot.trim() || 'v1.0',
      modelo: modelo.trim() || 'gpt-4o',
      status,
      provedor,
      system_prompt: systemPrompt.trim() || null,
      temperatura: Number(temperatura) || 0,
      top_p: Number(topP) || 1,
      max_tokens: Number(maxTokens) || 512,
    }

    setSalvando(true)
    setErroFormulario(null)

    try {
      if (editando) {
        await api.chatbots.update(editando.id, payload)
      } else {
        const criado = await api.chatbots.create(payload)
        setSelecionadoId(criado.id)
      }

      setModalBot(false)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErroFormulario(mensagemDeErro(falha, 'Não foi possível salvar o bot.'))
    } finally {
      setSalvando(false)
    }
  }

  /** Solicita a exclusão do bot selecionado (modal customizado). */
  function excluirBot() {
    if (!selecionado || !ehAdmin) return
    setBotExcluindo(selecionado)
  }

  /** Executa a exclusão confirmada do bot. */
  async function confirmarExclusaoBot() {
    if (!botExcluindo) return

    try {
      await api.chatbots.remove(botExcluindo.id)
      setBotExcluindo(null)
      setSelecionadoId(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível excluir o bot.'))
      setBotExcluindo(null)
    }
  }

  /** Cancela a exclusão do bot. */
  function cancelarExclusaoBot() {
    setBotExcluindo(null)
  }

  // ---- Versões de configuração ----

  /** Carrega as versões do bot selecionado. */
  async function carregarVersoes() {
    if (!selecionado) return
    try {
      setErroVersoes(null)
      setVersoes(await api.chatbots.versoes(selecionado.id))
    } catch (falha) {
      setErroVersoes(mensagemDeErro(falha, 'Não foi possível carregar as versões.'))
    }
  }

  /** Abre o modal de versões. */
  async function abrirVersoes() {
    setModalVersoes(true)
    await carregarVersoes()
  }

  /** Congela a configuração atual em uma nova versão. */
  async function criarVersao() {
    if (!selecionado) return
    try {
      await api.chatbots.criarVersao(selecionado.id)
      await carregarVersoes()
    } catch (falha) {
      setErroVersoes(mensagemDeErro(falha, 'Não foi possível criar a versão.'))
    }
  }

  /** Reaplica uma versão no bot. */
  async function restaurarVersao(versao: ChatbotVersao) {
    if (!selecionado) return
    try {
      await api.chatbots.restaurarVersao(selecionado.id, versao.id)
      setVersao((valor) => valor + 1)
      setModalVersoes(false)
    } catch (falha) {
      setErroVersoes(mensagemDeErro(falha, 'Não foi possível restaurar a versão.'))
    }
  }

  /** Marca uma versão como publicada. */
  async function publicarVersao(versao: ChatbotVersao) {
    if (!selecionado) return
    try {
      await api.chatbots.publicarVersao(selecionado.id, versao.id)
      await carregarVersoes()
    } catch (falha) {
      setErroVersoes(mensagemDeErro(falha, 'Não foi possível publicar a versão.'))
    }
  }

  // ---- Atividade (auditoria do bot) ----

  /** Carrega a trilha de auditoria do bot selecionado. */
  async function carregarAtividade() {
    if (!selecionado) return
    setCarregandoAtividade(true)
    setErroAtividade(null)
    try {
      const pagina = await api.chatbots.atividade(selecionado.id, { limit: 100 })
      setAtividades(pagina.items)
    } catch (falha) {
      setErroAtividade(mensagemDeErro(falha, 'Não foi possível carregar a atividade.'))
    } finally {
      setCarregandoAtividade(false)
    }
  }

  /** Abre o modal de atividade do bot. */
  async function abrirAtividade() {
    setModalAtividade(true)
    await carregarAtividade()
  }

  // ---- Suítes de avaliação ----

  /** Seleciona uma suíte e carrega cenários e execuções. */
  async function selecionarSuite(suiteId: number) {
    setSuiteSelecionadaId(suiteId)
    setExecucao(null)
    try {
      const [listaCenarios, listaExecucoes] = await Promise.all([
        api.avaliacao.cenarios(suiteId),
        api.avaliacao.execucoes(suiteId),
      ])
      setCenarios(listaCenarios)
      setExecucoes(listaExecucoes)
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível carregar a suíte.'))
    }
  }

  /** Carrega as suítes do bot e seleciona uma. */
  async function carregarSuites() {
    if (!selecionado) return
    try {
      setErroAvaliacao(null)
      const lista = await api.avaliacao.suites(selecionado.id)
      setSuites(lista)
      const alvo = lista.find((suite) => suite.id === suiteSelecionadaId) ?? lista[0] ?? null
      if (alvo) {
        await selecionarSuite(alvo.id)
      } else {
        setSuiteSelecionadaId(null)
        setCenarios([])
        setExecucoes([])
      }
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível carregar as suítes.'))
    }
  }

  /** Abre o modal de avaliação. */
  async function abrirAvaliacao() {
    setModalAvaliacao(true)
    setExecucao(null)
    await carregarSuites()
  }

  /** Cria uma suíte de teste. */
  async function criarSuite() {
    if (!selecionado || !novaSuite.trim()) return
    try {
      const criada = await api.avaliacao.criarSuite(selecionado.id, {
        nome: novaSuite.trim(),
      })
      setNovaSuite('')
      await carregarSuites()
      await selecionarSuite(criada.id)
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível criar a suíte.'))
    }
  }

  /** Remove a suíte selecionada. */
  async function removerSuite(suiteId: number) {
    try {
      await api.avaliacao.removerSuite(suiteId)
      if (suiteSelecionadaId === suiteId) setSuiteSelecionadaId(null)
      await carregarSuites()
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível remover a suíte.'))
    }
  }

  /** Adiciona um cenário à suíte selecionada. */
  async function adicionarCenario(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!selecionado || !suiteSelecionadaId) return
    if (!cenarioNome.trim() || !cenarioEntrada.trim()) {
      setErroAvaliacao('Informe o nome e a entrada do cenário.')
      return
    }

    try {
      await api.avaliacao.criarCenario(suiteSelecionadaId, {
        nome: cenarioNome.trim(),
        entrada: cenarioEntrada.trim(),
        expectativas: {
          contem: termos(cenarioContem),
          nao_contem: termos(cenarioNaoContem),
          minimo_caracteres: Number(cenarioMinimo) || 0,
        },
      })
      setCenarioNome('')
      setCenarioEntrada('')
      setCenarioContem('')
      setCenarioNaoContem('')
      setCenarioMinimo('')
      setCenarios(await api.avaliacao.cenarios(suiteSelecionadaId))
      setSuites(await api.avaliacao.suites(selecionado.id))
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível criar o cenário.'))
    }
  }

  /** Remove um cenário. */
  async function removerCenario(cenarioId: number) {
    if (!selecionado || !suiteSelecionadaId) return
    try {
      await api.avaliacao.removerCenario(cenarioId)
      setCenarios(await api.avaliacao.cenarios(suiteSelecionadaId))
      setSuites(await api.avaliacao.suites(selecionado.id))
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível remover o cenário.'))
    }
  }

  /** Executa a suíte selecionada contra a configuração atual do bot. */
  async function executarSuite() {
    if (!suiteSelecionadaId || executando) return
    setExecutando(true)
    setErroAvaliacao(null)
    try {
      const resultado = await api.avaliacao.executar(suiteSelecionadaId)
      setExecucao(resultado)
      setExecucoes(await api.avaliacao.execucoes(suiteSelecionadaId))
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível executar a suíte.'))
    } finally {
      setExecutando(false)
    }
  }

  /** Carrega o detalhe de uma execução anterior. */
  async function abrirExecucao(execucaoId: number) {
    try {
      setExecucao(await api.avaliacao.execucao(execucaoId))
    } catch (falha) {
      setErroAvaliacao(mensagemDeErro(falha, 'Não foi possível carregar a execução.'))
    }
  }

  return (
    <div className="page chatbots-page">
      <aside className="panel bots-panel">
        <div className="bots-head">
          <div>
            <h3>Chatbots</h3>
            <span className="muted">{bots.length} bot(s) configurado(s)</span>
          </div>
          <button
            className="icon-btn"
            title="Atualizar"
            onClick={() => setVersao((valor) => valor + 1)}
          >
            <IconRefresh size={16} />
          </button>
        </div>

        <div className="bots-list">
          {carregandoBots &&
            Array.from({ length: 4 }, (_, indice) => (
              <div className="bot-row" key={`esqueleto-${indice}`} aria-hidden="true">
                <Skeleton avatar />
                <span className="bot-row-body">
                  <Skeleton largura="media" />
                  <Skeleton largura="curta" />
                </span>
              </div>
            ))}
          {!carregandoBots && bots.length === 0 && (
            <div className="empty-inline">Nenhum bot cadastrado.</div>
          )}
          {!carregandoBots &&
            bots.map((bot) => (
              <button
                className={`bot-row${bot.id === selecionadoId ? ' active' : ''}`}
                key={bot.id}
                onClick={() => setSelecionadoId(bot.id)}
              >
                <span className={`bot-avatar ${bot.status.toLowerCase()}`}>
                  <IconBot size={19} />
                </span>
                <span className="bot-row-body">
                  <strong>{bot.nome}</strong>
                  <span>{bot.descricao || 'Sem descrição'}</span>
                </span>
                <span className={`pill pill-${classeStatus(bot.status)}`}>
                  {rotuloStatus(bot.status)}
                </span>
              </button>
            ))}
        </div>

        {total > 0 && (
          <div className="pagination compact">
            <button
              className="btn-ghost sm"
              disabled={pagina === 1 || carregandoBots}
              onClick={() => setPagina((atual) => atual - 1)}
              aria-label="Página anterior"
            >
              <IconChevronRight size={14} style={{ transform: 'rotate(180deg)' }} />
            </button>
            <span>
              {(pagina - 1) * LIMITE + 1}–{Math.min(pagina * LIMITE, total)} de {total}
            </span>
            <button
              className="btn-ghost sm"
              disabled={pagina * LIMITE >= total || carregandoBots}
              onClick={() => setPagina((atual) => atual + 1)}
              aria-label="Próxima página"
            >
              <IconChevronRight size={14} />
            </button>
          </div>
        )}

        {ehAdmin && (
          <button className="btn-primary bots-create" onClick={abrirNovoBot}>
            <IconPlus size={17} /> Criar novo bot
          </button>
        )}
      </aside>

      <section className="panel chat-panel">
        {!selecionado ? (
          <div className="empty-state">
            <IconBot size={34} />
            <strong>Nenhum chatbot selecionado</strong>
            <span>
              {ehAdmin
                ? 'Crie um bot para começar a conversar.'
                : 'Aguarde um administrador configurar um bot.'}
            </span>
          </div>
        ) : (
          <>
            <header className="chat-head">
              <div className="chat-bot">
                <span className={`bot-avatar ${selecionado.status.toLowerCase()}`}>
                  <IconBot size={20} />
                </span>
                <div>
                  <h3>{selecionado.nome}</h3>
                  <span>
                    <i
                      className={`status-dot${selecionado.status === 'OFFLINE' ? '' : ' on'}`}
                    />{' '}
                    {selecionado.versao} · {rotuloStatus(selecionado.status)}
                  </span>
                </div>
              </div>

              <div className="chat-meta">
                <div className="chat-modos" role="tablist" aria-label="Canal da conversa">
                  <button
                    role="tab"
                    aria-selected={canal === 'PRODUCAO'}
                    className={`modo-btn${canal === 'PRODUCAO' ? ' active' : ''}`}
                    onClick={() => setCanal('PRODUCAO')}
                  >
                    Produção
                  </button>
                  <button
                    role="tab"
                    aria-selected={canal === 'PLAYGROUND'}
                    className={`modo-btn${canal === 'PLAYGROUND' ? ' active' : ''}`}
                    onClick={() => setCanal('PLAYGROUND')}
                  >
                    Playground
                  </button>
                </div>
                <span className="chip">Modelo: {selecionado.modelo}</span>
                <span className="chip">IA: {rotuloProvedor(selecionado.provedor)}</span>
                <span className="chip model-chip">
                  Criado em {formatarData(selecionado.data_criacao)}
                </span>
                <button
                  className="icon-btn"
                  title="Limpar este canal"
                  onClick={() => {
                    if (canal === 'PRODUCAO') setConfirmarLimpeza(true)
                    else void limparConversa()
                  }}
                >
                  <IconRefresh size={15} />
                </button>
                {ehAdmin && (
                  <>
                    <button
                      className="icon-btn"
                      title="Versões de configuração"
                      onClick={() => void abrirVersoes()}
                    >
                      <IconChevronRight size={16} />
                    </button>
                    <button
                      className="icon-btn"
                      title="Avaliação de IA"
                      onClick={() => void abrirAvaliacao()}
                    >
                      <IconDots size={18} />
                    </button>
                    <button
                      className="icon-btn"
                      title="Atividade do bot"
                      onClick={() => void abrirAtividade()}
                    >
                      <GeoAudit size={16} />
                    </button>
                    <button
                      className="icon-btn"
                      title="Editar bot"
                      onClick={() => abrirEdicaoBot(selecionado)}
                    >
                      <IconPlus size={16} />
                    </button>
                    <button
                      className="icon-btn danger"
                      title="Excluir bot"
                      onClick={excluirBot}
                    >
                      <IconTrash size={16} />
                    </button>
                  </>
                )}
              </div>
            </header>

            <div className="chat-body" ref={corpoRef}>
              {carregandoMensagens && (
                <div className="empty-inline">Carregando mensagens...</div>
              )}

              {!carregandoMensagens && mensagens.length === 0 && (
                <div className="empty-state">
                  <IconBot size={30} />
                  <strong>
                    {canal === 'PLAYGROUND' ? 'Playground vazio' : 'Comece uma conversa'}
                  </strong>
                  <span>
                    {canal === 'PLAYGROUND'
                      ? 'Teste prompts e configurações aqui sem poluir o histórico real.'
                      : `Envie uma mensagem para ${selecionado.nome}.`}
                  </span>
                </div>
              )}

              {!carregandoMensagens &&
                mensagens.map((mensagem) => {
                  const ehUsuario = mensagem.papel === 'USER'
                  return (
                    <div
                      className={`msg ${ehUsuario ? 'user' : 'assistant'}`}
                      key={mensagem.id}
                    >
                      <span className={`msg-avatar ${ehUsuario ? 'user' : 'assistant'}`}>
                        {ehUsuario ? (
                          <b>{usuario.nome_completo.charAt(0).toUpperCase()}</b>
                        ) : (
                          <IconBot size={15} />
                        )}
                      </span>
                      <div className="msg-bubble">
                        <p>{mensagem.conteudo}</p>
                        <span className="msg-meta">
                          {new Date(mensagem.criado_em).toLocaleTimeString('pt-BR', {
                            hour: '2-digit',
                            minute: '2-digit',
                          })}
                          {mensagem.latencia_ms != null && ` · ${mensagem.latencia_ms} ms`}
                          {mensagem.tokens_usados != null && ` · ${mensagem.tokens_usados} tokens`}
                        </span>
                        {!ehUsuario && mensagem.id > 0 && (
                          <div className="msg-acoes">
                            <button
                              className={mensagem.avaliacao === 1 ? 'ativa' : ''}
                              title="Resposta útil"
                              aria-label="Resposta útil"
                              onClick={() => void avaliar(mensagem, 1)}
                            >
                              👍
                            </button>
                            <button
                              className={mensagem.avaliacao === -1 ? 'ativa ruim' : ''}
                              title="Resposta ruim"
                              aria-label="Resposta ruim"
                              onClick={() => void avaliar(mensagem, -1)}
                            >
                              👎
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  )
                })}

              {pensando && (
                <div className="msg assistant">
                  <span className="msg-avatar assistant">
                    <IconBot size={15} />
                  </span>
                  <div className="msg-bubble typing">
                    <i />
                    <i />
                    <i />
                  </div>
                </div>
              )}
            </div>

            {erro && <div className="form-error">{erro}</div>}

            <footer className="composer">
              <form className="composer-box" onSubmit={enviarFormulario}>
                <textarea
                  rows={1}
                  value={input}
                  placeholder={
                    selecionado.status === 'OFFLINE'
                      ? 'Bot offline. Reative-o para enviar mensagens.'
                      : canal === 'PLAYGROUND'
                        ? 'Mensagem no playground (não afeta o histórico de produção)...'
                        : `Envie uma mensagem para ${selecionado.nome}...`
                  }
                  disabled={selecionado.status === 'OFFLINE'}
                  onChange={(evento) => setInput(evento.target.value)}
                  onKeyDown={(evento) => {
                    if (evento.key === 'Enter' && !evento.shiftKey) {
                      evento.preventDefault()
                      void enviar(evento.currentTarget.value)
                    }
                  }}
                />
                <button
                  type="submit"
                  className="composer-send"
                  aria-label="Enviar"
                  disabled={!input.trim() || pensando || selecionado.status === 'OFFLINE'}
                >
                  <IconSend size={17} />
                </button>
              </form>
              <div className="composer-hints">
                <span>
                  <b>Shift+Enter</b> para nova linha
                </span>
                <span className="muted">
                  {canal === 'PLAYGROUND'
                    ? 'Playground: as mensagens não se misturam com o histórico real.'
                    : 'A IA pode cometer erros — verifique informações críticas.'}
                </span>
              </div>
            </footer>
          </>
        )}
      </section>

      {modalBot && (
        <Modal
          titulo={editando ? 'Editar chatbot' : 'Novo chatbot'}
          onClose={() => setModalBot(false)}
        >
          <form className="form-grid" onSubmit={salvarBot}>
            <label className="field">
              <span>Nome</span>
              <input
                type="text"
                value={nome}
                onChange={(evento) => setNome(evento.target.value)}
                placeholder="Ex.: Assistente Financeiro"
              />
            </label>

            <label className="field">
              <span>Descrição</span>
              <textarea
                rows={2}
                value={descricao}
                onChange={(evento) => setDescricao(evento.target.value)}
                placeholder="Opcional"
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Versão</span>
                <input
                  type="text"
                  value={versaoBot}
                  onChange={(evento) => setVersaoBot(evento.target.value)}
                  placeholder="v1.0"
                />
              </label>

              <label className="field">
                <span>Provedor</span>
                <select
                  value={provedor}
                  onChange={(evento) => setProvedor(evento.target.value as ProvedorIA)}
                >
                  <option value="simulado">Simulado (regras locais)</option>
                  <option value="openai_compativel">OpenAI-compatível (API real)</option>
                </select>
              </label>

              <label className="field">
                <span>Modelo</span>
                <input
                  type="text"
                  value={modelo}
                  onChange={(evento) => setModelo(evento.target.value)}
                  placeholder="gpt-4o"
                />
              </label>
            </div>

            <label className="field">
              <span>System prompt (doutrina)</span>
              <textarea
                rows={4}
                value={systemPrompt}
                onChange={(evento) => setSystemPrompt(evento.target.value)}
                placeholder="Ex.: Você é o assistente financeiro da Focus. Responda em português, de forma objetiva, e nunca invente valores."
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>Temperatura</span>
                <input
                  type="number"
                  step="0.1"
                  min="0"
                  max="2"
                  value={temperatura}
                  onChange={(evento) => setTemperatura(evento.target.value)}
                />
              </label>

              <label className="field">
                <span>Top-p</span>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="1"
                  value={topP}
                  onChange={(evento) => setTopP(evento.target.value)}
                />
              </label>

              <label className="field">
                <span>Máx. tokens</span>
                <input
                  type="number"
                  min="1"
                  max="32000"
                  value={maxTokens}
                  onChange={(evento) => setMaxTokens(evento.target.value)}
                />
              </label>
            </div>

            <label className="field">
              <span>Status</span>
              <select
                value={status}
                onChange={(evento) => setStatus(evento.target.value as StatusChatbot)}
              >
                <option value="ACTIVE">Ativo</option>
                <option value="ONLINE">Online</option>
                <option value="IDLE">Ocioso</option>
                <option value="OFFLINE">Offline</option>
              </select>
            </label>

            {erroFormulario && <div className="form-error">{erroFormulario}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setModalBot(false)}
              >
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvando}>
                {salvando ? 'Salvando...' : editando ? 'Salvar alterações' : 'Criar bot'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modalVersoes && (
        <Modal titulo="Versões de configuração" onClose={() => setModalVersoes(false)}>
          <div className="versoes-topo">
            <span className="muted">
              Cada versão congela prompt, parâmetros e provedor do bot.
            </span>
            <button className="btn-primary sm" onClick={() => void criarVersao()}>
              <IconPlus size={15} /> Criar versão
            </button>
          </div>

          {erroVersoes && <div className="form-error">{erroVersoes}</div>}

          {versoes.length === 0 && (
            <div className="empty-inline">Nenhuma versão salva ainda.</div>
          )}

          <div className="versoes-lista">
            {versoes.map((versaoItem) => (
              <div className="versao-item" key={versaoItem.id}>
                <div className="versao-info">
                  <strong>
                    v{versaoItem.numero}{' '}
                    {versaoItem.publicada && <span className="pill pill-green">publicada</span>}
                  </strong>
                  <span className="muted">{resumoVersao(versaoItem.config)}</span>
                  <span className="muted">
                    {new Date(versaoItem.criada_em).toLocaleString('pt-BR')}
                  </span>
                </div>
                <div className="versao-acoes">
                  <button
                    className="btn-ghost sm"
                    onClick={() => void restaurarVersao(versaoItem)}
                  >
                    Restaurar
                  </button>
                  <button
                    className="btn-ghost sm"
                    disabled={versaoItem.publicada}
                    onClick={() => void publicarVersao(versaoItem)}
                  >
                    Publicar
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {modalAtividade && (
        <Modal titulo="Atividade do bot" onClose={() => setModalAtividade(false)}>
          <div className="atividade-topo">
            <span className="muted">
              Alterações de configuração, versões, avaliações e execuções deste bot.
            </span>
            <button className="btn-ghost sm" onClick={() => void carregarAtividade()}>
              Atualizar
            </button>
          </div>

          {erroAtividade && <div className="form-error">{erroAtividade}</div>}
          {carregandoAtividade && <div className="empty-inline">Carregando atividade...</div>}
          {!carregandoAtividade && atividades.length === 0 && (
            <div className="empty-inline">Nenhum evento registrado ainda.</div>
          )}

          <div className="atividade-lista">
            {atividades.map((item) => (
              <div className="atividade-item" key={item.id}>
                <div className="atividade-item-topo">
                  <span className="pill pill-violet">{item.acao}</span>
                  <span className="muted">
                    {new Date(item.criado_em).toLocaleString('pt-BR')}
                  </span>
                </div>
                <span className="atividade-detalhes">{formatarDetalhes(item.detalhes)}</span>
                <span className="muted atividade-meta">
                  {item.usuario_nome ?? 'Sistema'} · {item.entidade}
                  {item.entidade_id ? ` #${item.entidade_id}` : ''}
                </span>
              </div>
            ))}
          </div>
        </Modal>
      )}

      {modalAvaliacao && (
        <Modal titulo="Avaliação de IA" onClose={() => setModalAvaliacao(false)}>
          <div className="avaliacao-layout">
            <aside className="avaliacao-suites">
              {ehAdmin && (
                <div className="avaliacao-nova-suite">
                  <input
                    type="text"
                    value={novaSuite}
                    placeholder="Nova suíte..."
                    onChange={(evento) => setNovaSuite(evento.target.value)}
                    onKeyDown={(evento) => {
                      if (evento.key === 'Enter') {
                        evento.preventDefault()
                        void criarSuite()
                      }
                    }}
                  />
                  <button
                    className="icon-btn"
                    title="Criar suíte"
                    onClick={() => void criarSuite()}
                  >
                    <IconPlus size={16} />
                  </button>
                </div>
              )}

              {suites.map((suite) => (
                <div
                  key={suite.id}
                  className={`suite-item${suite.id === suiteSelecionadaId ? ' active' : ''}`}
                >
                  <button className="suite-btn" onClick={() => void selecionarSuite(suite.id)}>
                    <strong>{suite.nome}</strong>
                    <span>{suite.total_cenarios} cenário(s)</span>
                  </button>
                  {ehAdmin && (
                    <button
                      className="icon-btn danger sm"
                      title="Remover suíte"
                      onClick={() => void removerSuite(suite.id)}
                    >
                      <IconTrash size={13} />
                    </button>
                  )}
                </div>
              ))}

              {suites.length === 0 && (
                <div className="empty-inline">
                  {ehAdmin
                    ? 'Nenhuma suíte. Crie a primeira acima.'
                    : 'Nenhuma suíte configurada.'}
                </div>
              )}
            </aside>

            <section className="avaliacao-conteudo">
              {erroAvaliacao && <div className="form-error">{erroAvaliacao}</div>}

              {!suiteSelecionadaId ? (
                <div className="empty-inline">Selecione uma suíte para ver os cenários.</div>
              ) : (
                <>
                  <header className="avaliacao-head">
                    <span className="muted">
                      {cenarios.length} cenário(s) · execuções recentes abaixo
                    </span>
                    <button
                      className="btn-primary sm"
                      disabled={executando || cenarios.length === 0}
                      onClick={() => void executarSuite()}
                    >
                      {executando ? 'Executando...' : 'Executar suíte'}
                    </button>
                  </header>

                  {ehAdmin && (
                    <form className="avaliacao-form" onSubmit={adicionarCenario}>
                      <div className="form-row">
                        <label className="field">
                          <span>Nome do cenário</span>
                          <input
                            type="text"
                            value={cenarioNome}
                            onChange={(evento) => setCenarioNome(evento.target.value)}
                            placeholder="Ex.: Abertura de ticket"
                          />
                        </label>
                        <label className="field">
                          <span>Mínimo de caracteres</span>
                          <input
                            type="number"
                            min="0"
                            value={cenarioMinimo}
                            onChange={(evento) => setCenarioMinimo(evento.target.value)}
                            placeholder="0"
                          />
                        </label>
                      </div>
                      <label className="field">
                        <span>Entrada (mensagem enviada ao bot)</span>
                        <textarea
                          rows={2}
                          value={cenarioEntrada}
                          onChange={(evento) => setCenarioEntrada(evento.target.value)}
                          placeholder="Ex.: Preciso abrir um ticket no Jira"
                        />
                      </label>
                      <div className="form-row">
                        <label className="field">
                          <span>Deve conter (separado por vírgulas)</span>
                          <input
                            type="text"
                            value={cenarioContem}
                            onChange={(evento) => setCenarioContem(evento.target.value)}
                            placeholder="jira, ticket"
                          />
                        </label>
                        <label className="field">
                          <span>Não pode conter</span>
                          <input
                            type="text"
                            value={cenarioNaoContem}
                            onChange={(evento) => setCenarioNaoContem(evento.target.value)}
                            placeholder="impossível, não sei"
                          />
                        </label>
                      </div>
                      <button type="submit" className="btn-ghost sm">
                        <IconPlus size={14} /> Adicionar cenário
                      </button>
                    </form>
                  )}

                  <div className="avaliacao-cenarios">
                    {cenarios.map((cenario) => (
                      <div className="cenario-item" key={cenario.id}>
                        <div>
                          <strong>{cenario.nome}</strong>
                          <span className="muted">{cenario.entrada}</span>
                          <span className="cenario-expectativas">
                            {(cenario.expectativas.contem ?? []).map((termo) => (
                              <span className="pill pill-green" key={`c-${termo}`}>
                                +{termo}
                              </span>
                            ))}
                            {(cenario.expectativas.nao_contem ?? []).map((termo) => (
                              <span className="pill pill-red" key={`n-${termo}`}>
                                −{termo}
                              </span>
                            ))}
                          </span>
                        </div>
                        {ehAdmin && (
                          <button
                            className="icon-btn danger sm"
                            title="Remover cenário"
                            onClick={() => void removerCenario(cenario.id)}
                          >
                            <IconTrash size={13} />
                          </button>
                        )}
                      </div>
                    ))}
                    {cenarios.length === 0 && (
                      <div className="empty-inline">Nenhum cenário nesta suíte.</div>
                    )}
                  </div>

                  {execucoes.length > 0 && (
                    <div className="avaliacao-historico">
                      <span className="muted">Execuções:</span>
                      {execucoes.slice(0, 8).map((item) => (
                        <button
                          key={item.id}
                          className="execucao-btn"
                          onClick={() => void abrirExecucao(item.id)}
                        >
                          #{item.id} · {item.aprovados}/{item.total}
                        </button>
                      ))}
                    </div>
                  )}

                  {execucao && (
                    <div className="avaliacao-resultados">
                      <header className="avaliacao-head">
                        <strong>
                          Execução #{execucao.id} · {execucao.aprovados}/{execucao.total}{' '}
                          aprovados
                        </strong>
                        <span
                          className={`pill ${
                            execucao.aprovados === execucao.total ? 'pill-green' : 'pill-amber'
                          }`}
                        >
                          {execucao.status}
                        </span>
                      </header>

                      {execucao.resultados.map((resultado) => (
                        <div
                          className={`resultado-item${resultado.aprovado ? '' : ' reprovado'}`}
                          key={resultado.id}
                        >
                          <div className="resultado-topo">
                            <span className={`pill ${resultado.aprovado ? 'pill-green' : 'pill-red'}`}>
                              {resultado.aprovado ? 'Aprovado' : 'Reprovado'}
                            </span>
                            <span className="muted">
                              {resultado.latencia_ms != null && `${resultado.latencia_ms} ms`}
                            </span>
                          </div>
                          <p className="resultado-entrada">
                            <b>Entrada:</b> {resultado.entrada}
                          </p>
                          <p className="resultado-resposta">
                            <b>Resposta:</b> {resultado.resposta || '(sem resposta)'}
                          </p>
                          {resultado.detalhes?.falhas && resultado.detalhes.falhas.length > 0 && (
                            <ul className="resultado-falhas">
                              {resultado.detalhes.falhas.map((falha) => (
                                <li key={falha}>{falha}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </>
              )}
            </section>
          </div>
        </Modal>
      )}

      {botExcluindo && (
        <ConfirmModal
          titulo="Excluir chatbot"
          mensagem={`Tem certeza que deseja excluir o chatbot "${botExcluindo.nome}"? Esta ação não pode ser desfeita.`}
          tipo="exclusao"
          textoConfirmar="Excluir"
          onConfirmar={confirmarExclusaoBot}
          onCancelar={cancelarExclusaoBot}
        />
      )}

      {confirmarLimpeza && (
        <ConfirmModal
          titulo="Limpar histórico de produção"
          mensagem={
            ehAdmin
              ? 'Todas as mensagens deste canal para este bot serão apagadas. Deseja continuar?'
              : 'Suas mensagens deste canal serão apagadas. Deseja continuar?'
          }
          tipo="exclusao"
          textoConfirmar="Limpar"
          onConfirmar={() => void limparConversa()}
          onCancelar={() => setConfirmarLimpeza(false)}
        />
      )}
    </div>
  )
}
