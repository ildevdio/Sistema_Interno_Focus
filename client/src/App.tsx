import { useEffect, useLayoutEffect, useState } from 'react'
import './App.css'
import { api, clearTokens, getAccessToken } from './api/client'
import type { Usuario } from './api/types'
import Login from './components/Login'
import Shell from './components/Shell'
import GlowCursor from './components/GlowCursor'
import { ErrorBoundary } from './components/ErrorBoundary'
import { BrandMark } from './components/icons'
import { applyTheme, getTheme } from './theme'

/**
 * Raiz da aplicação.
 * Controla a sessão: restaura o usuário a partir do token salvo, exibe o login
 * quando não há sessão válida e delega o restante para o Shell.
 */
function App() {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(true)
  const [saindoDoLogin, setSaindoDoLogin] = useState(false)

  // Aplica o tema salvo antes da primeira pintura para evitar "flash" de cor.
  useLayoutEffect(() => {
    applyTheme(getTheme())
  }, [])

  useEffect(() => {
    let ativo = true

    // Se existe token local, valida com /auth/me antes de mostrar o sistema.
    async function restaurarSessao() {
      if (!getAccessToken()) {
        setCarregando(false)
        return
      }

      try {
        const atual = await api.auth.me()
        if (ativo) setUsuario(atual)
      } catch {
        // Token inválido/expirado: limpa a sessão e volta para o login.
        clearTokens()
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    void restaurarSessao()
    return () => {
      ativo = false
    }
  }, [])

  if (carregando) {
    return (
      <>
        <GlowCursor />
        <div className="app-loading">
          <BrandMark size={72} />
          <span className="app-loading-rule" aria-hidden="true" />
          <span className="app-loading-label">Carregando sessão</span>
          <span className="spinner" />
        </div>
      </>
    )
  }

  // Mantém o Login montado por um instante para a saída acontecer antes do Shell.
  function concluirLogin(atual: Usuario) {
    setSaindoDoLogin(true)
    window.setTimeout(() => {
      setUsuario(atual)
      setSaindoDoLogin(false)
    }, 240)
  }

  if (!usuario) {
    return (
      <>
        <GlowCursor />
        <Login onLogin={concluirLogin} saindo={saindoDoLogin} />
      </>
    )
  }

  return (
    <>
      <GlowCursor />
      <ErrorBoundary>
        <Shell
          usuario={usuario}
          onUsuarioAtualizado={setUsuario}
          onLogout={() => {
            clearTokens()
            setUsuario(null)
          }}
        />
      </ErrorBoundary>
    </>
  )
}

export default App
