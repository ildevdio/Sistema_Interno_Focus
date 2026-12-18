import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type { Empresa, EmpresaPayload } from '../api/types'
import ConfirmModal from './ConfirmModal'
import Modal from './Modal'
import PageHeader from './PageHeader'
import { GeoEmpresas, IconEdit, IconPlus, IconRefresh, IconTrash } from './icons'

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/** Formata CNPJ (14 dígitos) como 00.000.000/0000-00. */
function formatarCnpj(cnpj: string | null): string {
  if (!cnpj) return '—'
  const digitos = cnpj.replace(/\D/g, '')
  if (digitos.length !== 14) return cnpj
  return `${digitos.slice(0, 2)}.${digitos.slice(2, 5)}.${digitos.slice(5, 8)}/${digitos.slice(8, 12)}-${digitos.slice(12)}`
}

/** Formata CEP (8 dígitos) como 00000-000. */
function formatarCep(cep: string | null): string {
  if (!cep) return ''
  const digitos = cep.replace(/\D/g, '')
  return digitos.length === 8 ? `${digitos.slice(0, 5)}-${digitos.slice(5)}` : cep
}

/** Campos do formulário de cadastro de empresa. */
interface FormEmpresa {
  nome: string
  cnpj: string
  slogan: string
  cep: string
  logradouro: string
  numero: string
  bairro: string
  cidade: string
  estado: string
  ativo: boolean
}

const FORM_VAZIO: FormEmpresa = {
  nome: '',
  cnpj: '',
  slogan: '',
  cep: '',
  logradouro: '',
  numero: '',
  bairro: '',
  cidade: '',
  estado: '',
  ativo: true,
}

/**
 * Cadastro de empresas do painel interno Focus: lista, cria e edita os dados
 * cadastrais (CNPJ, slogan, endereço) e exclui empresas sem usuários.
 */
export default function Empresas() {
  const [itens, setItens] = useState<Empresa[]>([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  // Formulário de criação/edição
  const [modal, setModal] = useState(false)
  const [editando, setEditando] = useState<Empresa | null>(null)
  const [form, setForm] = useState<FormEmpresa>(FORM_VAZIO)
  const [salvando, setSalvando] = useState(false)
  const [erroFormulario, setErroFormulario] = useState<string | null>(null)

  // Confirmação de exclusão
  const [excluindo, setExcluindo] = useState<Empresa | null>(null)

  useEffect(() => {
    let ativo = true

    async function carregar() {
      setCarregando(true)
      setErro(null)
      try {
        const pagina = await api.empresas.list({ limit: 500 })
        if (ativo) setItens(pagina.items)
      } catch (falha) {
        if (ativo) setErro(mensagemDeErro(falha, 'Não foi possível carregar as empresas.'))
      } finally {
        if (ativo) setCarregando(false)
      }
    }

    void carregar()
    return () => {
      ativo = false
    }
  }, [versao])

  /** Atualiza um campo do formulário preservando os demais. */
  function alterarCampo<K extends keyof FormEmpresa>(campo: K, valor: FormEmpresa[K]) {
    setForm((atual) => ({ ...atual, [campo]: valor }))
  }

  /** Abre o formulário para uma nova empresa. */
  function abrirNova() {
    setEditando(null)
    setForm(FORM_VAZIO)
    setErroFormulario(null)
    setModal(true)
  }

  /** Abre o formulário com os dados da empresa selecionada. */
  function abrirEdicao(empresa: Empresa) {
    setEditando(empresa)
    setForm({
      nome: empresa.nome,
      cnpj: formatarCnpj(empresa.cnpj) === '—' ? '' : formatarCnpj(empresa.cnpj),
      slogan: empresa.slogan ?? '',
      cep: formatarCep(empresa.cep),
      logradouro: empresa.logradouro ?? '',
      numero: empresa.numero ?? '',
      bairro: empresa.bairro ?? '',
      cidade: empresa.cidade ?? '',
      estado: empresa.estado ?? '',
      ativo: empresa.ativo,
    })
    setErroFormulario(null)
    setModal(true)
  }

  /** Cria ou atualiza a empresa no backend. */
  async function salvar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = form.nome.trim()
    if (nomeLimpo.length < 2) {
      setErroFormulario('Informe o nome da empresa.')
      return
    }

    const payload: EmpresaPayload = {
      nome: nomeLimpo,
      cnpj: form.cnpj.trim() || null,
      slogan: form.slogan.trim() || null,
      cep: form.cep.trim() || null,
      logradouro: form.logradouro.trim() || null,
      numero: form.numero.trim() || null,
      bairro: form.bairro.trim() || null,
      cidade: form.cidade.trim() || null,
      estado: form.estado.trim().toUpperCase() || null,
      ativo: form.ativo,
    }

    setSalvando(true)
    setErroFormulario(null)
    try {
      if (editando) {
        await api.empresas.update(editando.id, payload)
      } else {
        await api.empresas.create(payload)
      }
      setModal(false)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErroFormulario(mensagemDeErro(falha, 'Não foi possível salvar a empresa.'))
    } finally {
      setSalvando(false)
    }
  }

  /** Confirma a exclusão da empresa selecionada. */
  async function confirmarExclusao() {
    if (!excluindo) return
    try {
      await api.empresas.remove(excluindo.id)
      setExcluindo(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível excluir a empresa.'))
      setExcluindo(null)
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Empresas cadastradas"
        subtitle="Gerencie as empresas da plataforma."
        actions={
          <>
            <button
              type="button"
              className="btn-ghost"
              onClick={() => setVersao((valor) => valor + 1)}
            >
              <IconRefresh size={16} />
              <span>Atualizar</span>
            </button>
            <button type="button" className="btn-primary" onClick={abrirNova}>
              <IconPlus size={16} />
              <span>Nova empresa</span>
            </button>
          </>
        }
      />

      <div className="card">
        {erro && (
          <div className="form-error" style={{ marginBottom: 12 }}>
            {erro}
          </div>
        )}

        {carregando ? (
          <div className="empty-inline">Carregando empresas...</div>
        ) : itens.length === 0 ? (
          <div className="empty-inline">Nenhuma empresa cadastrada.</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Empresa</th>
                  <th>CNPJ</th>
                  <th>Slug</th>
                  <th>Slogan</th>
                  <th>Status</th>
                  <th>Ações</th>
                </tr>
              </thead>
              <tbody>
                {itens.map((empresa) => (
                  <tr key={empresa.id}>
                    <td>
                      <span className="empresa-celula">
                        <span className="empresa-avatar" aria-hidden="true">
                          <GeoEmpresas size={16} />
                        </span>
                        <strong>{empresa.nome}</strong>
                      </span>
                    </td>
                    <td className="muted">{formatarCnpj(empresa.cnpj)}</td>
                    <td className="muted">{empresa.slug ?? '—'}</td>
                    <td className="muted">{empresa.slogan ?? '—'}</td>
                    <td>
                      <span className={`pill ${empresa.ativo ? 'pill-green' : 'pill-red'}`}>
                        {empresa.ativo ? 'Ativa' : 'Inativa'}
                      </span>
                    </td>
                    <td>
                      <div className="linha-acoes">
                        <button
                          type="button"
                          className="icon-btn sm"
                          title="Editar empresa"
                          aria-label={`Editar ${empresa.nome}`}
                          onClick={() => abrirEdicao(empresa)}
                        >
                          <IconEdit size={14} />
                        </button>
                        <button
                          type="button"
                          className="icon-btn sm danger"
                          title="Excluir empresa"
                          aria-label={`Excluir ${empresa.nome}`}
                          onClick={() => setExcluindo(empresa)}
                        >
                          <IconTrash size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modal && (
        <Modal
          titulo={editando ? 'Editar empresa' : 'Nova empresa'}
          onClose={() => setModal(false)}
        >
          <form className="form-grid" onSubmit={salvar}>
            <div className="form-row">
              <label className="field">
                <span>Nome da empresa</span>
                <input
                  type="text"
                  value={form.nome}
                  onChange={(evento) => alterarCampo('nome', evento.target.value)}
                  placeholder="Ex.: Focus Solutions"
                />
              </label>
              <label className="field">
                <span>CNPJ</span>
                <input
                  type="text"
                  value={form.cnpj}
                  onChange={(evento) => alterarCampo('cnpj', evento.target.value)}
                  placeholder="00.000.000/0000-00"
                />
              </label>
            </div>

            <label className="field">
              <span>Slogan</span>
              <input
                type="text"
                value={form.slogan}
                onChange={(evento) => alterarCampo('slogan', evento.target.value)}
                placeholder="Ex.: Plataforma de Gestão"
              />
            </label>

            <div className="form-row">
              <label className="field">
                <span>CEP</span>
                <input
                  type="text"
                  value={form.cep}
                  onChange={(evento) => alterarCampo('cep', evento.target.value)}
                  placeholder="00000-000"
                />
              </label>
              <label className="field">
                <span>Logradouro</span>
                <input
                  type="text"
                  value={form.logradouro}
                  onChange={(evento) => alterarCampo('logradouro', evento.target.value)}
                  placeholder="Rua, avenida..."
                />
              </label>
            </div>

            <div className="form-row">
              <label className="field">
                <span>Número</span>
                <input
                  type="text"
                  value={form.numero}
                  onChange={(evento) => alterarCampo('numero', evento.target.value)}
                  placeholder="123"
                />
              </label>
              <label className="field">
                <span>Bairro</span>
                <input
                  type="text"
                  value={form.bairro}
                  onChange={(evento) => alterarCampo('bairro', evento.target.value)}
                  placeholder="Centro"
                />
              </label>
            </div>

            <div className="form-row">
              <label className="field">
                <span>Cidade</span>
                <input
                  type="text"
                  value={form.cidade}
                  onChange={(evento) => alterarCampo('cidade', evento.target.value)}
                  placeholder="São Paulo"
                />
              </label>
              <label className="field">
                <span>Estado</span>
                <input
                  type="text"
                  value={form.estado}
                  maxLength={2}
                  onChange={(evento) => alterarCampo('estado', evento.target.value)}
                  placeholder="SP"
                />
              </label>
            </div>

            <label className="check-linha">
              <input
                type="checkbox"
                checked={form.ativo}
                onChange={(evento) => alterarCampo('ativo', evento.target.checked)}
              />
              <span>Empresa ativa</span>
            </label>

            {erroFormulario && <div className="form-error">{erroFormulario}</div>}

            <div className="form-actions">
              <button type="button" className="btn-ghost" onClick={() => setModal(false)}>
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvando}>
                {salvando ? 'Salvando...' : editando ? 'Salvar alterações' : 'Criar empresa'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {excluindo && (
        <ConfirmModal
          titulo="Excluir empresa"
          mensagem={`Tem certeza que deseja excluir a empresa "${excluindo.nome}"? Empresas com usuários vinculados não podem ser excluídas.`}
          tipo="exclusao"
          textoConfirmar="Excluir"
          onConfirmar={() => void confirmarExclusao()}
          onCancelar={() => setExcluindo(null)}
        />
      )}
    </div>
  )
}
