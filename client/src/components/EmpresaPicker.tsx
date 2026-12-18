import { useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type { Usuario } from '../api/types'
import Modal from './Modal'
import { GeoEmpresas, IconCheck, IconRefresh } from './icons'

interface EmpresaPickerProps {
  /** Usuário autenticado ainda sem empresa vinculada. */
  usuario: Usuario
  /** Recebe o usuário atualizado após o vínculo. */
  onVinculado: (usuario: Usuario) => void
  /** Encerra a sessão (opção "sair" do modal). */
  onLogout: () => void
}

type Etapa = 'escolha' | 'convite' | 'workspace' | 'pendente'

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/**
 * Modal de vínculo da conta a uma empresa.
 *
 * Aparece quando o usuário autenticado ainda não pertence a nenhuma empresa:
 * - "Tenho um convite": informa o código da empresa e envia uma solicitação
 *   aos administradores dela;
 * - "Quero criar meu Workspace": cadastra a empresa e vincula o usuário como
 *   administrador.
 */
export default function EmpresaPicker({
  usuario,
  onVinculado,
  onLogout,
}: EmpresaPickerProps) {
  const [etapa, setEtapa] = useState<Etapa>('escolha')
  const [codigo, setCodigo] = useState('')
  const [mensagemConvite, setMensagemConvite] = useState('')
  const [nomeEmpresa, setNomeEmpresa] = useState('')
  const [cnpj, setCnpj] = useState('')
  const [slogan, setSlogan] = useState('')
  const [cidade, setCidade] = useState('')
  const [estado, setEstado] = useState('')
  const [salvando, setSalvando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)

  /** Volta para a escolha limpando os avisos. */
  function voltar() {
    setEtapa('escolha')
    setErro(null)
    setAviso(null)
  }

  /** Envia a solicitação de entrada na empresa do código informado. */
  async function solicitarConvite(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setErro(null)
    setAviso(null)
    setSalvando(true)
    try {
      await api.onboarding.solicitarEntrada({
        codigo: codigo.trim(),
        mensagem: mensagemConvite.trim() || null,
      })
      setEtapa('pendente')
      setAviso('Solicitação enviada! Aguarde a aprovação dos administradores.')
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível enviar a solicitação.'))
    } finally {
      setSalvando(false)
    }
  }

  /** Cria o workspace e vincula o usuário como administrador. */
  async function criarWorkspace(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setErro(null)
    setAviso(null)
    setSalvando(true)
    try {
      await api.onboarding.criarWorkspace({
        nome: nomeEmpresa.trim(),
        cnpj: cnpj.replace(/\D/g, '') || null,
        slogan: slogan.trim() || null,
        cidade: cidade.trim() || null,
        estado: estado.trim().toUpperCase() || null,
      })
      // Recarrega o usuário já vinculado para liberar o sistema.
      const atualizado = await api.auth.me()
      onVinculado(atualizado)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível criar o workspace.'))
    } finally {
      setSalvando(false)
    }
  }

  /** Reconsulta o vínculo (a aprovação pode ter acontecido nesse meio tempo). */
  async function atualizarStatus() {
    setErro(null)
    setSalvando(true)
    try {
      const atualizado = await api.auth.me()
      if (atualizado.empresa_id) {
        onVinculado(atualizado)
      } else {
        setAviso('Ainda aguardando aprovação dos administradores da empresa.')
      }
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível atualizar o status.'))
    } finally {
      setSalvando(false)
    }
  }

  return (
    <Modal titulo="Bem-vindo ao Librarium" onClose={() => {}} fechavel={false}>
      <div style={{ display: 'grid', gap: 16 }}>
        <p className="muted" style={{ margin: 0 }}>
          Olá, {usuario.nome_completo.split(' ')[0]}! Sua conta ainda não está
          vinculada a uma empresa. Escolha como continuar:
        </p>

        {erro && <div className="form-error">{erro}</div>}
        {aviso && <div className="form-success">{aviso}</div>}

        {etapa === 'escolha' && (
          <div style={{ display: 'grid', gap: 12 }}>
            <button
              type="button"
              className="card"
              style={{ textAlign: 'left', padding: 16, cursor: 'pointer' }}
              onClick={() => {
                setErro(null)
                setAviso(null)
                setEtapa('convite')
              }}
            >
              <strong>Tenho um convite</strong>
              <p className="muted" style={{ marginTop: 6 }}>
                Informe o código da empresa. Os administradores dela recebem
                sua solicitação de entrada.
              </p>
            </button>

            <button
              type="button"
              className="card"
              style={{ textAlign: 'left', padding: 16, cursor: 'pointer' }}
              onClick={() => {
                setErro(null)
                setAviso(null)
                setEtapa('workspace')
              }}
            >
              <strong>Quero criar meu Workspace</strong>
              <p className="muted" style={{ marginTop: 6 }}>
                Cadastre sua empresa e comece como administrador, com 14 dias
                de trial.
              </p>
            </button>

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={onLogout}>
                Sair
              </button>
            </div>
          </div>
        )}

        {etapa === 'convite' && (
          <form className="form-grid" onSubmit={solicitarConvite}>
            <label className="field">
              <span>Código da empresa</span>
              <input
                type="text"
                value={codigo}
                onChange={(evento) => setCodigo(evento.target.value)}
                placeholder="Ex.: focus"
                maxLength={80}
              />
              <small className="muted">
                O código é o identificador curto da empresa, informado pelo
                administrador dela.
              </small>
            </label>

            <label className="field">
              <span>Mensagem (opcional)</span>
              <input
                type="text"
                value={mensagemConvite}
                onChange={(evento) => setMensagemConvite(evento.target.value)}
                placeholder="Conte quem é você para agilizar a aprovação"
                maxLength={255}
              />
            </label>

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={voltar}>
                Voltar
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={salvando || codigo.trim().length < 2}
              >
                {salvando ? 'Enviando...' : 'Enviar solicitação'}
              </button>
            </div>
          </form>
        )}

        {etapa === 'pendente' && (
          <div style={{ display: 'grid', gap: 12 }}>
            <div
              style={{ display: 'flex', gap: 12, alignItems: 'center' }}
              className="card"
            >
              <IconCheck size={18} />
              <div>
                <strong>Solicitação enviada</strong>
                <p className="muted" style={{ marginTop: 4 }}>
                  Assim que os administradores da empresa aprovarem, sua conta
                  é vinculada automaticamente no próximo acesso.
                </p>
              </div>
            </div>

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={voltar}>
                Voltar
              </button>
              <button
                type="button"
                className="btn-primary"
                disabled={salvando}
                onClick={() => void atualizarStatus()}
              >
                <IconRefresh size={14} /> {salvando ? 'Verificando...' : 'Verificar status'}
              </button>
            </div>
          </div>
        )}

        {etapa === 'workspace' && (
          <form className="form-grid" onSubmit={criarWorkspace}>
            <label className="field">
              <span>Nome da empresa</span>
              <input
                type="text"
                value={nomeEmpresa}
                onChange={(evento) => setNomeEmpresa(evento.target.value)}
                placeholder="Ex.: Minha Empresa"
                maxLength={150}
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>CNPJ (opcional)</span>
                <input
                  type="text"
                  value={cnpj}
                  onChange={(evento) => setCnpj(evento.target.value)}
                  placeholder="00.000.000/0000-00"
                  maxLength={18}
                />
              </label>

              <label className="field">
                <span>Slogan (opcional)</span>
                <input
                  type="text"
                  value={slogan}
                  onChange={(evento) => setSlogan(evento.target.value)}
                  placeholder="Uma frase curta sobre a empresa"
                  maxLength={255}
                />
              </label>
            </div>

            <div className="form-row">
              <label className="field">
                <span>Cidade (opcional)</span>
                <input
                  type="text"
                  value={cidade}
                  onChange={(evento) => setCidade(evento.target.value)}
                  maxLength={120}
                />
              </label>

              <label className="field">
                <span>UF (opcional)</span>
                <input
                  type="text"
                  value={estado}
                  onChange={(evento) => setEstado(evento.target.value)}
                  placeholder="SP"
                  maxLength={2}
                />
              </label>
            </div>

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={voltar}>
                Voltar
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={salvando || nomeEmpresa.trim().length < 2}
              >
                {salvando ? 'Criando...' : 'Criar Workspace'}
              </button>
            </div>
          </form>
        )}

        <div className="muted" style={{ display: 'flex', gap: 8, alignItems: 'center', fontSize: 12 }}>
          <GeoEmpresas size={14} />
          <span>Seu espaço de dados fica isolado por empresa.</span>
        </div>
      </div>
    </Modal>
  )
}
