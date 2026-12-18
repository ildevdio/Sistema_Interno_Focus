import { useState } from 'react'
import type { FormEvent, PointerEvent } from 'react'
import { api, ApiError, saveTokens } from '../api/client'
import type { Usuario } from '../api/types'
import {
  BrandMark,
  GeoBacklog,
  GeoBilling,
  GeoCalendar,
  GeoChatbots,
  GeoFiles,
  GeoNotebooks,
  IconEye,
  IconEyeOff,
} from './icons'
import ThemePicker from './ThemePicker'

interface LoginProps {
  /** Chamado após autenticar e carregar os dados do usuário. */
  onLogin: (usuario: Usuario) => void
  /** Dispara a animação de saída antes da troca para o Shell. */
  saindo?: boolean
}

/** Ação pendente recebida por link de e-mail (convite ou reset de senha). */
interface AcaoLink {
  acao: 'convite' | 'reset'
  token: string
}

type Modo = 'login' | 'cadastro' | 'recuperar'

const modules = [
  { icon: GeoFiles, name: 'Arquivos' },
  { icon: GeoCalendar, name: 'Agenda' },
  { icon: GeoBilling, name: 'Mensalidades' },
  { icon: GeoBacklog, name: 'Sessões' },
  { icon: GeoNotebooks, name: 'Notebooks' },
  { icon: GeoChatbots, name: 'Assistente IA' },
]

/** Lê ``?acao=convite|reset&token=...`` da URL. */
function lerAcaoDaUrl(): AcaoLink | null {
  const params = new URLSearchParams(window.location.search)
  const acao = params.get('acao')
  const token = params.get('token')
  if ((acao === 'convite' || acao === 'reset') && token) return { acao, token }
  return null
}

/** Remove os parâmetros do link da barra de endereço após o uso. */
function limparUrl(): void {
  window.history.replaceState(null, '', window.location.pathname)
}

/** Traduz erros da API em mensagens claras e acionáveis para a tela de login. */
function mensagemErroLogin(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status >= 500) {
      return 'Não foi possível acessar o sistema no momento. Verifique a conexão com o banco de dados ou contate o administrador.'
    }
    return error.message
  }
  return 'Não foi possível acessar o sistema. Tente novamente.'
}

export default function Login({ onLogin, saindo = false }: LoginProps) {
  const [modo, setModo] = useState<Modo>('login')
  const [linkAcao, setLinkAcao] = useState<AcaoLink | null>(lerAcaoDaUrl)
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [novaSenha, setNovaSenha] = useState('')
  const [confirmarSenha, setConfirmarSenha] = useState('')
  const [mostrarSenha, setMostrarSenha] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [mensagem, setMensagem] = useState<string | null>(null)
  const [linkDev, setLinkDev] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  const nomeLimpo = nome.trim()
  const emailLimpo = email.trim()

  // Explica por que o envio está bloqueado (inclusive quando o autofill
  // preenche apenas a senha deixando o e-mail vazio).
  const motivoDesabilitado: string | null = (() => {
    if (linkAcao) {
      if (!novaSenha || !confirmarSenha) return 'Preencha e confirme a nova senha.'
      if (novaSenha.length < 8) return 'A nova senha deve ter ao menos 8 caracteres.'
      if (novaSenha !== confirmarSenha) return 'As senhas não conferem.'
      return null
    }

    if (modo === 'recuperar') {
      return emailLimpo ? null : 'Informe seu e-mail para recuperar o acesso.'
    }

    if (modo === 'cadastro') {
      if (!nomeLimpo) return 'Informe seu nome completo para continuar.'
      if (!emailLimpo) return 'Informe seu e-mail para continuar.'
      if (!senha) return 'Informe sua senha para continuar.'
      return null
    }

    if (!emailLimpo && senha) return 'Informe seu e-mail para liberar o acesso.'
    if (!emailLimpo && !senha) return 'Informe seu e-mail e senha para acessar.'
    if (!emailLimpo) return 'Informe seu e-mail para acessar.'
    if (!senha) return 'Informe sua senha para acessar.'
    return null
  })()

  // O fundo do plano reage ao mouse via CSS custom properties (parallax).
  function moverPlano(evento: PointerEvent<HTMLElement>) {
    if (evento.pointerType !== 'mouse') return
    const caixa = evento.currentTarget.getBoundingClientRect()
    const x = ((evento.clientX - caixa.left) / caixa.width) * 2 - 1
    const y = ((evento.clientY - caixa.top) / caixa.height) * 2 - 1
    evento.currentTarget.style.setProperty('--mx', x.toFixed(3))
    evento.currentTarget.style.setProperty('--my', y.toFixed(3))
  }

  function sairPlano(evento: PointerEvent<HTMLElement>) {
    evento.currentTarget.style.setProperty('--mx', '0')
    evento.currentTarget.style.setProperty('--my', '0')
  }

  // Botão magnético: desloca alguns pixels na direção do ponteiro.
  function magnetizar(evento: PointerEvent<HTMLButtonElement>) {
    if (evento.pointerType !== 'mouse') return
    const caixa = evento.currentTarget.getBoundingClientRect()
    const dx = (evento.clientX - (caixa.left + caixa.width / 2)) / caixa.width
    const dy = (evento.clientY - (caixa.top + caixa.height / 2)) / caixa.height
    evento.currentTarget.style.setProperty('--dx', `${(dx * 7).toFixed(2)}px`)
    evento.currentTarget.style.setProperty('--dy', `${(dy * 4).toFixed(2)}px`)
  }

  function soltarBotao(evento: PointerEvent<HTMLButtonElement>) {
    evento.currentTarget.style.setProperty('--dx', '0px')
    evento.currentTarget.style.setProperty('--dy', '0px')
  }

  /** Troca de modo limpando os campos que não fazem sentido no novo formulário. */
  function trocarModo(novo: Modo) {
    setModo(novo)
    setErro(null)
    setMensagem(null)
    setLinkDev(null)
    setNome('')
    setEmail('')
    setSenha('')
    setNovaSenha('')
    setConfirmarSenha('')
  }

  async function handleSubmit(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (motivoDesabilitado) {
      setErro(motivoDesabilitado)
      return
    }

    setErro(null)
    setMensagem(null)
    setCarregando(true)

    try {
      // Link de convite/reset: define a nova senha e volta ao login.
      if (linkAcao) {
        const resposta =
          linkAcao.acao === 'convite'
            ? await api.auth.aceitarConvite(linkAcao.token, novaSenha)
            : await api.auth.resetarSenha(linkAcao.token, novaSenha)
        setMensagem(resposta.mensagem)
        setLinkAcao(null)
        limparUrl()
        setModo('login')
        setNovaSenha('')
        setConfirmarSenha('')
        return
      }

      // Recuperação: apenas solicita o link e exibe a resposta neutra.
      if (modo === 'recuperar') {
        const resposta = await api.auth.esqueciSenha(emailLimpo)
        setMensagem(resposta.mensagem)
        setLinkDev(resposta.link ?? null)
        return
      }

      // Cadastro: cria a conta (sem empresa) e já entra; o vínculo com a
      // empresa é escolhido na tela seguinte (convite ou criar workspace).
      if (modo === 'cadastro') {
        await api.auth.cadastro({
          nome_completo: nomeLimpo,
          email: emailLimpo,
          senha,
        })
      }

      const tokens = await api.auth.login(emailLimpo, senha)
      saveTokens(tokens)

      const usuario = await api.auth.me()
      onLogin(usuario)
    } catch (error) {
      setErro(mensagemErroLogin(error))
    } finally {
      setCarregando(false)
    }
  }

  const titulo = linkAcao
    ? linkAcao.acao === 'convite'
      ? 'Bem-vindo ao Librarium'
      : 'Definir nova senha'
    : modo === 'recuperar'
      ? 'Recuperar acesso'
      : modo === 'cadastro'
        ? 'Criar minha conta'
        : 'Entrar'

  const subtitulo = linkAcao
    ? 'Escolha a senha que você usará para acessar.'
    : modo === 'recuperar'
      ? 'Informe seu e-mail para receber o link de redefinição.'
      : modo === 'cadastro'
        ? 'Crie sua conta para começar a usar o Librarium.'
        : 'Use seu e-mail corporativo e senha para acessar.'

  return (
    <div className={`login${saindo ? ' login-exit' : ''}`}>
      <div className="login-theme">
        <ThemePicker />
      </div>

      <aside
        className="login-brand"
        onPointerMove={moverPlano}
        onPointerLeave={sairPlano}
      >
        <div className="login-brand-top">
          <div className="logo-mark" aria-hidden="true">
            <BrandMark size={72} />
          </div>
          <div className="logo-text">
            <strong>Librarium</strong>
            <span>Focus Solutions</span>
          </div>
        </div>

        <div className="login-brand-copy">
          <p className="login-brand-eyebrow">Tecnologia sob medida. Soluções que fazem sentido.</p>
          <h1>
            O acervo interno
            <br />
            da Focus Solutions.
          </h1>
          <p>
            Arquivos, agenda, mensalidades, backlog, documentação e assistentes
            reunidos em um só ambiente.
          </p>
        </div>

        <ul className="login-modules" aria-label="Módulos disponíveis">
          {modules.map((modulo) => {
            const Icone = modulo.icon
            return (
              <li className="login-module" key={modulo.name}>
                <Icone size={14} />
                <strong>{modulo.name}</strong>
              </li>
            )
          })}
        </ul>
      </aside>

      <main className="login-main">
        <div className="login-panel">
          <div className="login-panel-head">
            <div className="login-mobile-brand">
              <BrandMark size={60} />
              <strong>Librarium</strong>
            </div>
            <h2>{titulo}</h2>
            <p>{subtitulo}</p>
          </div>

          <form className="login-form" onSubmit={handleSubmit}>
            {!linkAcao && modo === 'cadastro' && (
              <label className="field">
                <span>Nome completo</span>
                <input
                  type="text"
                  placeholder="Seu nome completo"
                  autoComplete="name"
                  value={nome}
                  onChange={(evento) => setNome(evento.target.value)}
                />
              </label>
            )}

            {!linkAcao && (
              <label className="field">
                <span>E-mail</span>
                <input
                  type="email"
                  placeholder="voce@focus.com"
                  autoComplete="username"
                  value={email}
                  onChange={(evento) => setEmail(evento.target.value)}
                />
              </label>
            )}

            {!linkAcao && modo !== 'recuperar' && (
              <label className="field">
                <span>Senha</span>
                <div className="field-password">
                  <input
                    type={mostrarSenha ? 'text' : 'password'}
                    placeholder="Digite sua senha"
                    autoComplete={modo === 'cadastro' ? 'new-password' : 'current-password'}
                    value={senha}
                    onChange={(evento) => setSenha(evento.target.value)}
                  />
                  <button
                    type="button"
                    className="field-eye"
                    aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
                    onClick={() => setMostrarSenha((valor) => !valor)}
                  >
                    {mostrarSenha ? <IconEyeOff size={18} /> : <IconEye size={18} />}
                  </button>
                </div>
              </label>
            )}

            {linkAcao && (
              <>
                <label className="field">
                  <span>Nova senha</span>
                  <input
                    type="password"
                    placeholder="Mínimo 8 caracteres"
                    autoComplete="new-password"
                    value={novaSenha}
                    onChange={(evento) => setNovaSenha(evento.target.value)}
                  />
                </label>
                <label className="field">
                  <span>Confirmar nova senha</span>
                  <input
                    type="password"
                    placeholder="Repita a nova senha"
                    autoComplete="new-password"
                    value={confirmarSenha}
                    onChange={(evento) => setConfirmarSenha(evento.target.value)}
                  />
                </label>
              </>
            )}

            {erro && (
              <p className="form-error" role="alert">
                {erro}
              </p>
            )}

            {mensagem && (
              <p className="form-success" role="status">
                {mensagem}
              </p>
            )}

            {linkDev && (
              <p className="muted" style={{ fontSize: 13, wordBreak: 'break-all' }}>
                Link (dev): <a className="link" href={linkDev}>{linkDev}</a>
              </p>
            )}

            <div className="login-form-row">
              <span
                className="muted login-hint"
                id="login-submit-hint"
                aria-live="polite"
              >
                {motivoDesabilitado ??
                  (linkAcao
                    ? 'O link expira e só pode ser usado uma vez.'
                    : modo === 'recuperar'
                      ? 'Enviaremos um link válido por 1 hora.'
                      : modo === 'cadastro'
                        ? 'Depois você escolhe entrar por convite ou criar seu workspace.'
                        : 'Acesso restrito a colaboradores.')}
              </span>
              {modo === 'login' && (
                <button
                  type="button"
                  className="link"
                  onClick={() => trocarModo('recuperar')}
                >
                  Esqueci minha senha
                </button>
              )}
              {modo === 'login' && (
                <button
                  type="button"
                  className="link"
                  onClick={() => trocarModo('cadastro')}
                >
                  Criar minha conta
                </button>
              )}
              {modo !== 'login' && (
                <button
                  type="button"
                  className="link"
                  onClick={() => trocarModo('login')}
                >
                  Voltar ao login
                </button>
              )}
            </div>

            <button
              type="submit"
              className="btn-primary login-submit"
              aria-describedby="login-submit-hint"
              disabled={carregando || Boolean(motivoDesabilitado)}
              onPointerMove={magnetizar}
              onPointerLeave={soltarBotao}
            >
              {carregando
                ? linkAcao
                  ? 'Salvando...'
                  : modo === 'recuperar'
                    ? 'Enviando...'
                    : modo === 'cadastro'
                      ? 'Criando conta...'
                      : 'Entrando...'
                : linkAcao
                  ? 'Salvar nova senha'
                  : modo === 'recuperar'
                    ? 'Enviar link'
                    : modo === 'cadastro'
                      ? 'Criar conta e entrar'
                      : 'Acessar'}
            </button>
          </form>
        </div>

        <footer className="login-main-foot">
          <span>Uso interno</span>
          <span>Focus Solutions · Librarium</span>
        </footer>
      </main>
    </div>
  )
}
