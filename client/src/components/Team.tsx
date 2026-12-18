import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../api/client'
import type { Empresa, ModuloAcesso, Perfil, Setor, SolicitacaoEntrada, TipoAcesso, Usuario } from '../api/types'
import { TODOS_MODULOS, labelTipoAcesso, modulosEfetivos, podeAcessarModulo } from '../access'
import Modal from './Modal'
import Skeleton from './Skeleton'
import ConfirmModal from './ConfirmModal'
import ConfiguracaoBacklog from './ConfiguracaoBacklog'
import {
  IconCheck,
  IconChevronRight,
  IconEdit,
  IconPlus,
  IconSearch,
  IconTrash,
  IconUsers,
  IconX,
} from './icons'

interface TeamProps {
  /** Usuário autenticado; somente administradores gerenciam a equipe. */
  usuario: Usuario
}

/** Converte um erro desconhecido em mensagem legível. */
function mensagemDeErro(erro: unknown, padrao: string): string {
  return erro instanceof ApiError ? erro.message : padrao
}

/** Formata a data de cadastro/criação. */
function formatarData(iso: string): string {
  return new Date(iso).toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  })
}

export default function Team({ usuario }: TeamProps) {
  const [aba, setAba] = useState<'usuarios' | 'setores' | 'solicitacoes' | 'configuracao'>('usuarios')
  const [usuarios, setUsuarios] = useState<Usuario[]>([])
  const [setores, setSetores] = useState<Setor[]>([])
  const [empresas, setEmpresas] = useState<Empresa[]>([])
  const [solicitacoes, setSolicitacoes] = useState<SolicitacaoEntrada[]>([])
  const [carregandoSolicitacoes, setCarregandoSolicitacoes] = useState(false)
  const [totalUsuarios, setTotalUsuarios] = useState(0)
  const [totalSetores, setTotalSetores] = useState(0)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState<string | null>(null)
  const [versao, setVersao] = useState(0)

  // Paginação (skip/limit)
  const LIMITE = 10
  const [paginaUsuarios, setPaginaUsuarios] = useState(1)
  const [paginaSetores, setPaginaSetores] = useState(1)

  const [buscaInput, setBuscaInput] = useState('')
  const [busca, setBusca] = useState('')

  // Formulário de usuário
  const [modalUsuario, setModalUsuario] = useState(false)
  const [editandoUsuario, setEditandoUsuario] = useState<Usuario | null>(null)
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [cargo, setCargo] = useState('')
  const [perfil, setPerfil] = useState<Perfil>('MEMBRO')
  const [tipoAcesso, setTipoAcesso] = useState<TipoAcesso>('FOCUS')
  const [modulos, setModulos] = useState<ModuloAcesso[]>(['home','files','calendar','backlogs','notebooks','chatbots'])
  const [empresaId, setEmpresaId] = useState('')
  const [setorId, setSetorId] = useState('')
  const [ativo, setAtivo] = useState(true)
  const [modoConvite, setModoConvite] = useState(false)
  const [avisoUsuario, setAvisoUsuario] = useState<string | null>(null)
  const [salvandoUsuario, setSalvandoUsuario] = useState(false)
  const [erroUsuario, setErroUsuario] = useState<string | null>(null)

  // Formulário de setor
  const [modalSetor, setModalSetor] = useState(false)
  const [editandoSetor, setEditandoSetor] = useState<Setor | null>(null)
  const [nomeSetor, setNomeSetor] = useState('')
  const [descricaoSetor, setDescricaoSetor] = useState('')
  const [statusSetor, setStatusSetor] = useState<'ATIVO' | 'INATIVO'>('ATIVO')
  const [salvandoSetor, setSalvandoSetor] = useState(false)
  const [erroSetor, setErroSetor] = useState<string | null>(null)

  const ehAdmin = usuario.perfil === 'ADMIN'
  const ehFocusAdmin = ehAdmin && usuario.tipo_acesso === 'FOCUS'

  const MODULOS_OPCOES: { id: ModuloAcesso; label: string; interno?: boolean }[] = [
    { id: 'home', label: 'Início' },
    { id: 'files', label: 'Arquivos' },
    { id: 'calendar', label: 'Agenda' },
    { id: 'empresas', label: 'Empresas', interno: true },
    { id: 'assinatura', label: 'Assinatura' },
    { id: 'mensalidades', label: 'Mensalidades', interno: true },
    { id: 'backlogs', label: 'Backlog' },
    { id: 'notebooks', label: 'Notebooks' },
    { id: 'chatbots', label: 'Assistente IA' },
    { id: 'team', label: 'Equipe' },
    { id: 'audit', label: 'Auditoria', interno: true },
  ]

  function modulosPadrao(perfilNovo: Perfil, tipoNovo: TipoAcesso): ModuloAcesso[] {
    if (perfilNovo === 'ADMIN' && tipoNovo === 'FOCUS') return [...TODOS_MODULOS]
    if (perfilNovo === 'ADMIN') return ['home','files','calendar','assinatura','backlogs','notebooks','chatbots','team']
    return ['home','files','calendar','backlogs','notebooks','chatbots']
  }

  function alternarModulo(mod: ModuloAcesso) {
    setModulos((atual) => {
      const tem = atual.includes(mod)
      const next = tem ? atual.filter((m) => m !== mod) : [...atual, mod]
      if (!next.includes('home')) next.unshift('home')
      return next
    })
  }

  // Confirmação de exclusão de setor e desativação de usuário (substitui o window.confirm)
  const [setorExcluindo, setSetorExcluindo] = useState<Setor | null>(null)
  const [usuarioDesativando, setUsuarioDesativando] = useState<Usuario | null>(null)

  // Carrega usuários e setores. A listagem de usuários exige perfil ADMIN.
  useEffect(() => {
    let ativoEfeito = true

    async function carregar() {
      if (!ehAdmin) {
        setErro('Apenas administradores podem gerenciar a equipe.')
        setCarregando(false)
        return
      }

      setCarregando(true)
      setErro(null)

      try {
        const skipUsuarios = (paginaUsuarios - 1) * LIMITE
        const skipSetores = (paginaSetores - 1) * LIMITE
        const [pageUsuarios, pageSetores, listaEmpresas] = await Promise.all([
          api.usuarios.list({ skip: skipUsuarios, limit: LIMITE }),
          api.setores.list({ skip: skipSetores, limit: LIMITE }),
          ehFocusAdmin ? api.empresas.list({ limit: 500 }) : api.empresas.minha(),
        ])

        if (ativoEfeito) {
          setUsuarios(pageUsuarios.items)
          setTotalUsuarios(pageUsuarios.total)
          setSetores(pageSetores.items)
          setTotalSetores(pageSetores.total)
          setEmpresas('items' in listaEmpresas ? listaEmpresas.items : [listaEmpresas])
        }
      } catch (falha) {
        if (ativoEfeito) {
          setErro(mensagemDeErro(falha, 'Não foi possível carregar a equipe.'))
        }
      } finally {
        if (ativoEfeito) setCarregando(false)
      }
    }

    void carregar()
    return () => {
      ativoEfeito = false
    }
  }, [ehAdmin, ehFocusAdmin, paginaUsuarios, paginaSetores, LIMITE, versao])

  // Solicitações de entrada pendentes (visível apenas para administradores).
  useEffect(() => {
    if (aba !== 'solicitacoes' || !ehAdmin) return
    let ativoEfeito = true
    setCarregandoSolicitacoes(true)
    api.solicitacoesEntrada
      .list({ status: 'PENDENTE', limit: 100 })
      .then((pagina) => {
        if (ativoEfeito) setSolicitacoes(pagina.items)
      })
      .catch((falha) => {
        if (ativoEfeito) {
          setErro(mensagemDeErro(falha, 'Não foi possível carregar as solicitações.'))
        }
      })
      .finally(() => {
        if (ativoEfeito) setCarregandoSolicitacoes(false)
      })
    return () => {
      ativoEfeito = false
    }
  }, [aba, ehAdmin, versao])

  /** Aprova ou recusa uma solicitação de entrada. */
  async function decidirSolicitacao(
    item: SolicitacaoEntrada,
    decisao: 'APROVADA' | 'RECUSADA',
  ) {
    try {
      await api.solicitacoesEntrada.decidir(item.id, decisao)
      setSolicitacoes((atual) => atual.filter((s) => s.id !== item.id))
      // Recarrega a lista de usuários (aprovação vincula a pessoa à empresa).
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível responder a solicitação.'))
    }
  }

  const termo = busca.toLowerCase()

  const usuariosVisiveis = usuarios.filter((item) => {
    if (!termo) return true
    return [item.nome_completo, item.email, item.cargo ?? '']
      .join(' ')
      .toLowerCase()
      .includes(termo)
  })

  const setoresVisiveis = setores.filter((item) => {
    if (!termo) return true
    return [item.nome, item.descricao ?? ''].join(' ').toLowerCase().includes(termo)
  })

  /** Retorna o nome do setor a partir do id. */
  function nomeDoSetor(id: number | null): string {
    if (!id) return 'Sem setor'
    return setores.find((setor) => setor.id === id)?.nome ?? `Setor #${id}`
  }

  /** Aplica a busca digitada. */
  function submeterBusca(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setBusca(buscaInput.trim())
    if (aba === 'usuarios') setPaginaUsuarios(1)
    else if (aba === 'setores') setPaginaSetores(1)
  }

  /** Abre o modal de criação de usuário. */
  function abrirNovoUsuario() {
    setEditandoUsuario(null)
    setNome('')
    setEmail('')
    setSenha('')
    setCargo('')
    setPerfil('MEMBRO')
    setTipoAcesso('FOCUS')
    setModulos(modulosPadrao('MEMBRO', 'FOCUS'))
    setEmpresaId(usuario.empresa_id ? String(usuario.empresa_id) : '')
    setSetorId('')
    setAtivo(true)
    setModoConvite(false)
    setAvisoUsuario(null)
    setErroUsuario(null)
    setModalUsuario(true)
  }

  /** Abre o modal de edição de usuário. */
  function abrirEdicaoUsuario(item: Usuario) {
    setEditandoUsuario(item)
    setNome(item.nome_completo)
    setEmail(item.email)
    setSenha('')
    setCargo(item.cargo ?? '')
    setPerfil(item.perfil)
    setTipoAcesso(item.tipo_acesso ?? 'FOCUS')
    setModulos(modulosEfetivos(item))
    setEmpresaId(item.empresa_id ? String(item.empresa_id) : '')
    setSetorId(item.setor_id ? String(item.setor_id) : '')
    setAtivo(item.ativo)
    setModoConvite(false)
    setAvisoUsuario(null)
    setErroUsuario(null)
    setModalUsuario(true)
  }

  /** Cria ou atualiza um usuário. */
  async function salvarUsuario(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = nome.trim()
    const emailLimpo = email.trim()

    if (!nomeLimpo || !emailLimpo) {
      setErroUsuario('Informe nome e e-mail.')
      return
    }

    if (!editandoUsuario && !modoConvite) {
      if (senha.length < 8 || !/[a-zA-Z]/.test(senha) || !/\d/.test(senha)) {
        setErroUsuario('A senha deve ter ao menos 8 caracteres, com letras e números.')
        return
      }
    }

    const modulosLimpos = tipoAcesso === 'CLIENTE'
      ? modulos.filter((m) => m !== 'empresas' && m !== 'mensalidades' && m !== 'audit')
      : modulos

    const dadosBase = {
      nome_completo: nomeLimpo,
      email: emailLimpo,
      cargo: cargo.trim() || null,
      perfil,
      tipo_acesso: tipoAcesso,
      modulos_permitidos: modulosLimpos,
      ...(ehFocusAdmin ? { empresa_id: empresaId ? Number(empresaId) : null } : {}),
      setor_id: setorId ? Number(setorId) : null,
    }

    setSalvandoUsuario(true)
    setErroUsuario(null)

    try {
      if (editandoUsuario) {
        await api.usuarios.update(editandoUsuario.id, { ...dadosBase, ativo })
        setModalUsuario(false)
      } else if (modoConvite) {
        const resposta = await api.usuarios.convidar(dadosBase)
        setAvisoUsuario(
          resposta.link
            ? `Convite criado. Link: ${resposta.link}`
            : 'Convite enviado por e-mail.',
        )
      } else {
        await api.usuarios.create({ ...dadosBase, senha })
        setModalUsuario(false)
      }

      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErroUsuario(mensagemDeErro(falha, 'Não foi possível salvar o usuário.'))
    } finally {
      setSalvandoUsuario(false)
    }
  }

  /** Ativa um usuário diretamente ou solicita confirmação antes de desativar. */
  async function alternarUsuario(item: Usuario) {
    if (item.ativo) {
      setUsuarioDesativando(item)
      return
    }

    try {
      await api.usuarios.ativar(item.id)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível alterar o status do usuário.'))
    }
  }

  /** Executa a desativação confirmada do usuário. */
  async function confirmarDesativacaoUsuario() {
    if (!usuarioDesativando) return

    try {
      await api.usuarios.desativar(usuarioDesativando.id)
      setUsuarioDesativando(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível desativar o usuário.'))
      setUsuarioDesativando(null)
    }
  }

  /** Abre o modal de criação de setor. */
  function abrirNovoSetor() {
    setEditandoSetor(null)
    setNomeSetor('')
    setDescricaoSetor('')
    setStatusSetor('ATIVO')
    setErroSetor(null)
    setModalSetor(true)
  }

  /** Abre o modal de edição de setor. */
  function abrirEdicaoSetor(setor: Setor) {
    setEditandoSetor(setor)
    setNomeSetor(setor.nome)
    setDescricaoSetor(setor.descricao ?? '')
    setStatusSetor(setor.status)
    setErroSetor(null)
    setModalSetor(true)
  }

  /** Cria ou atualiza um setor. */
  async function salvarSetor(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const nomeLimpo = nomeSetor.trim()

    if (nomeLimpo.length < 2) {
      setErroSetor('O nome do setor deve ter ao menos 2 caracteres.')
      return
    }

    const payload = {
      nome: nomeLimpo,
      descricao: descricaoSetor.trim() || null,
      status: statusSetor,
    }

    setSalvandoSetor(true)
    setErroSetor(null)

    try {
      if (editandoSetor) {
        await api.setores.update(editandoSetor.id, payload)
      } else {
        // O endpoint de criação não recebe status; o setor nasce ativo.
        await api.setores.create({ nome: nomeLimpo, descricao: payload.descricao })
      }

      setModalSetor(false)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErroSetor(mensagemDeErro(falha, 'Não foi possível salvar o setor.'))
    } finally {
      setSalvandoSetor(false)
    }
  }

  /** Exclui um setor após confirmação (modal customizado). */
  async function excluirSetor(setor: Setor) {
    setSetorExcluindo(setor)
  }

  /** Executa a exclusão confirmada do setor. */
  async function confirmarExclusaoSetor() {
    if (!setorExcluindo) return

    try {
      await api.setores.remove(setorExcluindo.id)
      setSetorExcluindo(null)
      setVersao((valor) => valor + 1)
    } catch (falha) {
      setErro(mensagemDeErro(falha, 'Não foi possível excluir o setor.'))
      setSetorExcluindo(null)
    }
  }

  /** Cancela a exclusão do setor. */
  function cancelarExclusaoSetor() {
    setSetorExcluindo(null)
  }

  /** Retorna o nome da empresa a partir do id. */
  function nomeDaEmpresa(id: number | null): string {
    if (!id) return 'Sem empresa'
    return empresas.find((empresa) => empresa.id === id)?.nome ?? `Empresa #${id}`
  }

  return (
    <div className="page team-page">
      <div className="team-toolbar">
        <div className="tabs">
          <button
            className={`tab${aba === 'usuarios' ? ' active' : ''}`}
            onClick={() => {
              setAba('usuarios')
              setBusca('')
              setBuscaInput('')
              setPaginaUsuarios(1)
            }}
          >
            Usuários
          </button>
          <button
            className={`tab${aba === 'setores' ? ' active' : ''}`}
            onClick={() => {
              setAba('setores')
              setBusca('')
              setBuscaInput('')
              setPaginaSetores(1)
            }}
          >
            Setores
          </button>
          {ehAdmin && (
            <button
              className={`tab${aba === 'solicitacoes' ? ' active' : ''}`}
              onClick={() => {
                setAba('solicitacoes')
                setBusca('')
                setBuscaInput('')
              }}
            >
              Solicitações
            </button>
          )}
          {podeAcessarModulo(usuario, 'backlogs') && (
            <button
              className={`tab${aba === 'configuracao' ? ' active' : ''}`}
              onClick={() => {
                setAba('configuracao')
                setBusca('')
                setBuscaInput('')
              }}
            >
              Configuração
            </button>
          )}
        </div>

        <div className="nb-actions">
          {(aba === 'usuarios' || aba === 'setores') && (
            <form className="search-bar sm" onSubmit={submeterBusca}>
              <IconSearch size={16} />
              <input
                type="search"
                placeholder={aba === 'usuarios' ? 'Buscar usuários' : 'Buscar setores'}
                value={buscaInput}
                onChange={(evento) => setBuscaInput(evento.target.value)}
                aria-label="Buscar na equipe"
              />
            </form>
          )}

          {ehAdmin && (aba === 'usuarios' || aba === 'setores') && (
            <button
              className="btn-primary sm"
              onClick={aba === 'usuarios' ? abrirNovoUsuario : abrirNovoSetor}
            >
              <IconPlus size={15} />
              {aba === 'usuarios' ? 'Novo usuário' : 'Novo setor'}
            </button>
          )}
        </div>
      </div>

      {erro && <div className="form-error">{erro}</div>}

      {aba === 'usuarios' ? (
        <section className="panel">
          <div className="panel-head">
            <h3>Usuários</h3>
            <span className="muted">
              <IconUsers size={14} /> {usuariosVisiveis.length} de{' '}
              {totalUsuarios} total
            </span>
          </div>

          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>E-mail</th>
                  <th>Empresa</th>
                  <th>Setor</th>
                  <th>Acesso</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {carregando &&
                  Array.from({ length: 4 }, (_, indice) => (
                    <tr key={`esqueleto-usuario-${indice}`} aria-hidden="true">
                      <td><Skeleton largura="media" /></td>
                      <td><Skeleton largura="longa" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td />
                    </tr>
                  ))}

                {!carregando &&
                  usuariosVisiveis.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.nome_completo}</strong>
                        {item.cargo && <span className="cell-sub">{item.cargo}</span>}
                      </td>
                      <td className="muted">{item.email}</td>
                      <td>{nomeDaEmpresa(item.empresa_id)}</td>
                      <td>{nomeDoSetor(item.setor_id)}</td>
                      <td>
                        <span className="chip">
                          {(item.perfil === 'ADMIN' ? 'Administrador' : 'Membro') + ' · ' + labelTipoAcesso(item.tipo_acesso)}
                        </span>
                      </td>
                      <td>
                        <span className={`pill pill-${item.ativo ? 'green' : 'red'}`}>
                          {item.ativo ? 'Ativo' : 'Inativo'}
                        </span>
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="icon-btn sm"
                            title="Editar usuário"
                            onClick={() => abrirEdicaoUsuario(item)}
                          >
                            <IconEdit size={15} />
                          </button>
                          {item.id !== usuario.id && (
                            <button
                              className="icon-btn sm"
                              title={item.ativo ? 'Desativar usuário' : 'Ativar usuário'}
                              onClick={() => alternarUsuario(item)}
                            >
                              {item.ativo ? <IconX size={15} /> : <IconCheck size={15} />}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}

                {!carregando && usuariosVisiveis.length === 0 && (
                  <tr>
                    <td colSpan={7} className="muted">
                      Nenhum usuário encontrado.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="file-foot">
            <div className="pagination">
              <button
                className="btn-ghost sm"
                disabled={paginaUsuarios === 1 || carregando}
                onClick={() => setPaginaUsuarios((atual) => atual - 1)}
              >
                <IconChevronRight size={14} style={{ transform: 'rotate(180deg)' }} />
                Anterior
              </button>
              <span>
                {carregando
                  ? 'Carregando...'
                  : termo
                    ? `Exibindo ${usuariosVisiveis.length} de ${usuarios.length} usuário(s) desta página (filtros ativos)`
                    : `Exibindo ${usuarios.length > 0 ? (paginaUsuarios - 1) * LIMITE + 1 : 0} a ${Math.min(
                        paginaUsuarios * LIMITE,
                        totalUsuarios,
                      )} de ${totalUsuarios} usuário(s)`}
              </span>
              <button
                className="btn-ghost sm"
                disabled={
                  paginaUsuarios * LIMITE >= totalUsuarios || carregando
                }
                onClick={() => setPaginaUsuarios((atual) => atual + 1)}
              >
                Próximo
                <IconChevronRight size={14} />
              </button>
            </div>
            <span className="muted">Fonte: Sistema Focus</span>
          </div>
        </section>
      ) : aba === 'setores' ? (
        <section className="panel">
          <div className="panel-head">
            <h3>Setores</h3>
            <span className="muted">
              <IconUsers size={14} /> {setoresVisiveis.length} de{' '}
              {totalSetores} total
            </span>
          </div>

          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Nome</th>
                  <th>Descrição</th>
                  <th>Status</th>
                  <th>Criado em</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {carregando &&
                  Array.from({ length: 4 }, (_, indice) => (
                    <tr key={`esqueleto-setor-${indice}`} aria-hidden="true">
                      <td><Skeleton largura="media" /></td>
                      <td><Skeleton largura="longa" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td><Skeleton largura="curta" /></td>
                      <td />
                    </tr>
                  ))}

                {!carregando &&
                  setoresVisiveis.map((setor) => (
                    <tr key={setor.id}>
                      <td>
                        <strong>{setor.nome}</strong>
                      </td>
                      <td className="muted">{setor.descricao || 'Sem descrição'}</td>
                      <td>
                        <span
                          className={`pill pill-${setor.status === 'ATIVO' ? 'green' : 'red'}`}
                        >
                          {setor.status === 'ATIVO' ? 'Ativo' : 'Inativo'}
                        </span>
                      </td>
                      <td className="muted">{formatarData(setor.data_criacao)}</td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="icon-btn sm"
                            title="Editar setor"
                            onClick={() => abrirEdicaoSetor(setor)}
                          >
                            <IconEdit size={15} />
                          </button>
                          <button
                            className="icon-btn sm danger"
                            title="Excluir setor"
                            onClick={() => excluirSetor(setor)}
                          >
                            <IconTrash size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}

                {!carregando && setoresVisiveis.length === 0 && (
                  <tr>
                    <td colSpan={5} className="muted">
                      Nenhum setor encontrado.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="file-foot">
            <div className="pagination">
              <button
                className="btn-ghost sm"
                disabled={paginaSetores === 1 || carregando}
                onClick={() => setPaginaSetores((atual) => atual - 1)}
              >
                <IconChevronRight size={14} style={{ transform: 'rotate(180deg)' }} />
                Anterior
              </button>
              <span>
                {carregando
                  ? 'Carregando...'
                  : termo
                    ? `Exibindo ${setoresVisiveis.length} de ${setores.length} setor(es) desta página (filtros ativos)`
                    : `Exibindo ${setores.length > 0 ? (paginaSetores - 1) * LIMITE + 1 : 0} a ${Math.min(
                        paginaSetores * LIMITE,
                        totalSetores,
                      )} de ${totalSetores} setor(es)`}
              </span>
              <button
                className="btn-ghost sm"
                disabled={
                  paginaSetores * LIMITE >= totalSetores || carregando
                }
                onClick={() => setPaginaSetores((atual) => atual + 1)}
              >
                Próximo
                <IconChevronRight size={14} />
              </button>
            </div>
            <span className="muted">Fonte: Sistema Focus</span>
          </div>
        </section>
      ) : aba === 'solicitacoes' ? (
        <section className="panel">
          <div className="panel-head">
            <h3>Solicitações de entrada</h3>
            <span className="muted">
              <IconUsers size={14} /> {solicitacoes.length} pendente(s)
            </span>
          </div>

          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Pessoa</th>
                  <th>Mensagem</th>
                  <th>Recebida em</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {carregandoSolicitacoes && (
                  <tr>
                    <td colSpan={4} className="muted">
                      Carregando...
                    </td>
                  </tr>
                )}

                {!carregandoSolicitacoes &&
                  solicitacoes.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <strong>{item.usuario_nome || `Usuário #${item.usuario_id}`}</strong>
                        <span className="cell-sub">{item.usuario_email}</span>
                      </td>
                      <td className="muted">{item.mensagem || 'Sem mensagem'}</td>
                      <td className="muted">
                        {item.criado_em
                          ? new Date(item.criado_em).toLocaleString('pt-BR')
                          : '—'}
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            className="icon-btn sm"
                            title="Aprovar entrada"
                            onClick={() => void decidirSolicitacao(item, 'APROVADA')}
                          >
                            <IconCheck size={15} />
                          </button>
                          <button
                            className="icon-btn sm danger"
                            title="Recusar entrada"
                            onClick={() => void decidirSolicitacao(item, 'RECUSADA')}
                          >
                            <IconX size={15} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}

                {!carregandoSolicitacoes && solicitacoes.length === 0 && (
                  <tr>
                    <td colSpan={4} className="muted">
                      Nenhuma solicitação pendente.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="file-foot">
            <span className="muted">
              Aprovar vincula a pessoa à sua empresa.
            </span>
            <span className="muted">Fonte: Sistema Focus</span>
          </div>
        </section>
      ) : (
        <section className="panel">
          <div className="panel-head">
            <h3>Configuração das Sessões</h3>
            <span className="muted">Tipos, etapas e campos do backlog</span>
          </div>
          <ConfiguracaoBacklog ehAdmin={ehAdmin} />
        </section>
      )}

      {modalUsuario && (
        <Modal
          titulo={editandoUsuario ? 'Editar usuário' : 'Novo usuário'}
          onClose={() => setModalUsuario(false)}
        >
          <form className="form-grid" onSubmit={salvarUsuario}>
            <label className="field">
              <span>Nome completo</span>
              <input
                type="text"
                value={nome}
                onChange={(evento) => setNome(evento.target.value)}
                placeholder="Nome do colaborador"
                maxLength={150}
              />
            </label>

            <label className="field">
              <span>E-mail</span>
              <input
                type="email"
                value={email}
                onChange={(evento) => setEmail(evento.target.value)}
                placeholder="colaborador@focus.com"
              />
            </label>

            {!editandoUsuario && !modoConvite && (
              <label className="field">
                <span>Senha inicial</span>
                <input
                  type="password"
                  value={senha}
                  onChange={(evento) => setSenha(evento.target.value)}
                  placeholder="Mínimo 8 caracteres, com letras e números"
                  maxLength={128}
                />
              </label>
            )}

            {!editandoUsuario && (
              <label
                style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}
              >
                <input
                  type="checkbox"
                  checked={modoConvite}
                  onChange={(evento) => {
                    setModoConvite(evento.target.checked)
                    setAvisoUsuario(null)
                  }}
                />
                <span>
                  Enviar convite por e-mail (o usuário define a senha pelo link)
                </span>
              </label>
            )}

            <div className="form-row">
              <label className="field">
                <span>Cargo</span>
                <input
                  type="text"
                  value={cargo}
                  onChange={(evento) => setCargo(evento.target.value)}
                  placeholder="Opcional"
                  maxLength={100}
                />
              </label>

              <label className="field">
                <span>Setor</span>
                <select
                  value={setorId}
                  onChange={(evento) => setSetorId(evento.target.value)}
                >
                  <option value="">Sem setor</option>
                  {setores.map((setor) => (
                    <option key={setor.id} value={setor.id}>
                      {setor.nome}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="form-row">
              <label className="field">
                <span>Perfil</span>
                <select
                  value={perfil}
                  onChange={(evento) => {
                    const p = evento.target.value as Perfil
                    setPerfil(p)
                    setModulos(modulosPadrao(p, tipoAcesso))
                  }}
                >
                  <option value="MEMBRO">Membro</option>
                  <option value="ADMIN">Administrador</option>
                </select>
              </label>

              <label className="field">
                <span>Tipo de acesso</span>
                <select
                  value={tipoAcesso}
                  onChange={(evento) => {
                    const t = evento.target.value as TipoAcesso
                    setTipoAcesso(t)
                    setModulos((atual) => {
                      const base = atual.length ? atual : modulosPadrao(perfil, t)
                      return t === 'CLIENTE'
                        ? base.filter(
                            (m) => m !== 'empresas' && m !== 'mensalidades' && m !== 'audit',
                          )
                        : base
                    })
                  }}
                >
                  <option value="FOCUS">Interno Focus</option>
                  <option value="CLIENTE">Cliente</option>
                </select>
              </label>
            </div>

            {ehFocusAdmin && (
              <label className="field">
                <span>Empresa</span>
                <select
                  value={empresaId}
                  onChange={(evento) => setEmpresaId(evento.target.value)}
                >
                  <option value="">Empresa do administrador</option>
                  {empresas.map((empresa) => (
                    <option key={empresa.id} value={empresa.id}>
                      {empresa.nome}
                    </option>
                  ))}
                </select>
              </label>
            )}

            <div className="form-row">

              {editandoUsuario && editandoUsuario.id !== usuario.id && (
                <label className="field">
                  <span>Status</span>
                  <select
                    value={ativo ? 'ATIVO' : 'INATIVO'}
                    onChange={(evento) => setAtivo(evento.target.value === 'ATIVO')}
                  >
                    <option value="ATIVO">Ativo</option>
                    <option value="INATIVO">Inativo</option>
                  </select>
                </label>
              )}
            </div>

            <div className="field">
              <span>Módulos permitidos</span>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px 14px', paddingTop: 6 }}>
                {MODULOS_OPCOES.filter(
                  // Assinatura é módulo de cliente: não é oferecido ao time Focus.
                  (m) => !(m.id === 'assinatura' && tipoAcesso === 'FOCUS'),
                ).map((m) => {
                  const bloqueadoInterno = tipoAcesso === 'CLIENTE' && m.interno
                  return (
                    <label key={m.id} style={{ display: 'inline-flex', alignItems: 'center', gap: 8, opacity: bloqueadoInterno ? 0.5 : 1 }}>
                      <input
                        type="checkbox"
                        checked={modulos.includes(m.id)}
                        disabled={bloqueadoInterno || m.id === 'home'}
                        onChange={() => alternarModulo(m.id)}
                      />
                      <span>{m.label}{m.interno ? ' (Focus)' : ''}</span>
                    </label>
                  )
                })}
              </div>
              <small className="muted">Módulos internos (Mensalidades/Auditoria) ficam disponíveis apenas para acesso Interno Focus.</small>
            </div>

            {avisoUsuario && (
              <div className="form-success" style={{ wordBreak: 'break-all' }}>
                {avisoUsuario}
              </div>
            )}
            {erroUsuario && <div className="form-error">{erroUsuario}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setModalUsuario(false)}
              >
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvandoUsuario}>
                {salvandoUsuario
                  ? 'Salvando...'
                  : editandoUsuario
                    ? 'Salvar alterações'
                    : modoConvite
                      ? 'Enviar convite'
                      : 'Criar usuário'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modalSetor && (
        <Modal
          titulo={editandoSetor ? 'Editar setor' : 'Novo setor'}
          onClose={() => setModalSetor(false)}
        >
          <form className="form-grid" onSubmit={salvarSetor}>
            <label className="field">
              <span>Nome</span>
              <input
                type="text"
                value={nomeSetor}
                onChange={(evento) => setNomeSetor(evento.target.value)}
                placeholder="Ex.: Desenvolvimento"
                maxLength={100}
              />
            </label>

            <label className="field">
              <span>Descrição</span>
              <textarea
                rows={3}
                value={descricaoSetor}
                onChange={(evento) => setDescricaoSetor(evento.target.value)}
                placeholder="Opcional"
                maxLength={255}
              />
            </label>

            {editandoSetor && (
              <label className="field">
                <span>Status</span>
                <select
                  value={statusSetor}
                  onChange={(evento) =>
                    setStatusSetor(evento.target.value as 'ATIVO' | 'INATIVO')
                  }
                >
                  <option value="ATIVO">Ativo</option>
                  <option value="INATIVO">Inativo</option>
                </select>
              </label>
            )}

            {erroSetor && <div className="form-error">{erroSetor}</div>}

            <div className="form-actions">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setModalSetor(false)}
              >
                Cancelar
              </button>
              <button type="submit" className="btn-primary" disabled={salvandoSetor}>
                {salvandoSetor
                  ? 'Salvando...'
                  : editandoSetor
                    ? 'Salvar alterações'
                    : 'Criar setor'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {setorExcluindo && (
        <ConfirmModal
          titulo="Excluir setor"
          mensagem={`Tem certeza que deseja excluir o setor "${setorExcluindo.nome}"? Esta ação não pode ser desfeita.`}
          tipo="exclusao"
          textoConfirmar="Excluir"
          onConfirmar={confirmarExclusaoSetor}
          onCancelar={cancelarExclusaoSetor}
        />
      )}

      {usuarioDesativando && (
        <ConfirmModal
          titulo="Desativar usuário"
          mensagem={`Tem certeza que deseja desativar o usuário "${usuarioDesativando.nome_completo}"? Ele perderá o acesso até ser reativado.`}
          tipo="exclusao"
          textoConfirmar="Desativar"
          onConfirmar={confirmarDesativacaoUsuario}
          onCancelar={() => setUsuarioDesativando(null)}
        />
      )}
    </div>
  )
}
