/**
 * Cliente HTTP central da aplicação.
 *
 * Responsabilidades:
 * - montar a URL base da API;
 * - anexar o token JWT em todas as requisições autenticadas;
 * - renovar o access token automaticamente usando o refresh token;
 * - padronizar erros da API em uma única classe (ApiError);
 * - expor métodos tipados por recurso para os componentes.
 */
import type {
  Arquivo,
  ArquivoEstatisticas,
  Assinatura,
  AssinaturaAdminPayload,
  Auditoria,
  BacklogItem,
  BacklogPayload,
  CadastroPayload,
  BacklogCampoConfig,
  BacklogEtapaConfig,
  BacklogSessao,
  BacklogTipoConfig,
  CanalMensagem,
  Categoria,
  Chatbot,
  ChatbotPayload,
  ChatbotVersao,
  ChatMensagem,
  ChatResposta,
  ConvitePayload,
  ConviteResponse,
  DashboardResumo,
  Empresa,
  EmpresaPayload,
  ExecucaoAvaliacao,
  ExecucaoAvaliacaoResumo,
  Link,
  LinkPayload,
  Mensalidade,
  MensalidadePayload,
  MensalidadeResumo,
  Notebook,
  NotebookPayload,
  Notificacao,
  OnboardingPayload,
  OperacaoTokenResponse,
  Page,
  Pasta,
  Plano,
  PlanoPayload,
  Reuniao,
  ReuniaoPayload,
  RespostaBusca,
  Setor,
  SetorPayload,
  SolicitacaoEntrada,
  SolicitacaoPayload,
  TarefaPessoal,
  TarefaPayload,
  TestCenario,
  TestCenarioPayload,
  TestSuite,
  TestSuitePayload,
  TipoCampoBacklog,
  TokenResponse,
  Usuario,
  UsuarioCreatePayload,
  UsuarioSelfUpdatePayload,
  UsuarioUpdatePayload,
} from './types'

/** URL da API. Pode ser trocada por variável de ambiente no build. */
const API_URL = (
  (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8080/api'
).replace(/\/$/, '')

/** Chaves usadas no localStorage para persistir a sessão entre recarregamentos. */
const ACCESS_TOKEN_KEY = 'focus-access-token'
const REFRESH_TOKEN_KEY = 'focus-refresh-token'

/** Erro padronizado para que a interface consiga exibir mensagens amigáveis. */
export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** Recupera o access token salvo, se existir. */
export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

/** Recupera o refresh token salvo, se existir. */
export function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

/** Salva os dois tokens após login ou renovação. */
export function saveTokens(tokens: TokenResponse): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token)
  localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token)
}

/** Remove a sessão local. */
export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

/** Extrai a mensagem mais útil possível de um corpo de erro da API. */
function extrairDetalhe(payload: unknown, fallback: string): string {
  if (typeof payload === 'string' && payload.trim()) return payload
  if (payload && typeof payload === 'object') {
    const detail = (payload as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (item && typeof item === 'object' && 'msg' in item) {
            return String((item as { msg: unknown }).msg).replace(/^Value error,\s*/i, '')
          }
          return String(item)
        })
        .join('; ')
    }
  }
  return fallback
}

/** Monta query strings ignorando valores vazios. */
function queryString(params?: Record<string, string | number | boolean | null | undefined>): string {
  if (!params) return ''
  const search = new URLSearchParams()
  Object.entries(params).forEach(([chave, valor]) => {
    if (valor !== undefined && valor !== null && valor !== '') {
      search.append(chave, String(valor))
    }
  })
  const texto = search.toString()
  return texto ? `?${texto}` : ''
}

/** Evita disparar várias renovações simultâneas quando o token expira. */
let renovacaoEmAndamento: Promise<boolean> | null = null

/** Tenta renovar o access token com o refresh token salvo. */
export async function renovarToken(): Promise<boolean> {
  if (renovacaoEmAndamento) return renovacaoEmAndamento

  renovacaoEmAndamento = (async () => {
    const refreshToken = getRefreshToken()
    if (!refreshToken) return false

    try {
      const resposta = await fetch(`${API_URL}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      })

      if (!resposta.ok) {
        clearTokens()
        return false
      }

      const tokens = (await resposta.json()) as TokenResponse
      saveTokens(tokens)
      return true
    } catch {
      clearTokens()
      return false
    } finally {
      renovacaoEmAndamento = null
    }
  })()

  return renovacaoEmAndamento
}

/**
 * Executa uma requisição já com autenticação e renovação automática.
 * O retry acontece apenas uma vez para evitar loops infinitos.
 */
async function executarFetch(
  path: string,
  options: RequestInit = {},
  tentarRenovar = true,
): Promise<Response> {
  const headers = new Headers(options.headers)
  const token = getAccessToken()
  const body = options.body

  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (body && !(body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const resposta = await fetch(`${API_URL}${path}`, { ...options, headers })

  if (
    resposta.status === 401 &&
    tentarRenovar &&
    getRefreshToken() &&
    !path.startsWith('/auth/login') &&
    !path.startsWith('/auth/refresh') &&
    !path.startsWith('/auth/registrar')
  ) {
    const renovado = await renovarToken()
    if (renovado) return executarFetch(path, options, false)
  }

  return resposta
}

/** Faz uma requisição e devolve o JSON tipado, lançando ApiError em falhas. */
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const resposta = await executarFetch(path, options)
  const texto = await resposta.text()

  let payload: unknown = null
  if (texto) {
    try {
      payload = JSON.parse(texto)
    } catch {
      payload = texto
    }
  }

  if (!resposta.ok) {
    throw new ApiError(
      resposta.status,
      extrairDetalhe(payload, `Falha na requisição (${resposta.status})`),
    )
  }

  return payload as T
}

/** Faz uma requisição binária (download de arquivo). */
async function requestBlob(path: string): Promise<Blob> {
  const resposta = await executarFetch(path)
  if (!resposta.ok) {
    throw new ApiError(resposta.status, 'Não foi possível baixar o arquivo')
  }
  return resposta.blob()
}

/**
 * Fachada tipada da API.
 * Os componentes importam apenas `api` e não precisam montar URLs manualmente.
 */
export const api = {
  /** Autenticação: login, cadastro inicial, dados do usuário logado e troca de senha. */
  auth: {
    /** Autentica com e-mail/senha e devolve o par de tokens JWT. */
    login: (email: string, senha: string) =>
      request<TokenResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, senha }),
      }),

    /** Cadastra o primeiro administrador (permitido apenas com o banco vazio). */
    registrar: (dados: UsuarioCreatePayload) =>
      request<Usuario>('/auth/registrar', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),

    /** Cria uma conta sem empresa (vínculo escolhido depois). */
    cadastro: (dados: CadastroPayload) =>
      request<Usuario>('/auth/cadastro', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),

    /** Retorna o usuário autenticado a partir do token atual. */
    me: () => request<Usuario>('/auth/me'),

    /** Troca a senha do usuário logado informando a senha atual. */
    alterarSenha: (senha_atual: string, nova_senha: string) =>
      request<{ mensagem: string }>('/auth/alterar-senha', {
        method: 'POST',
        body: JSON.stringify({ senha_atual, nova_senha }),
      }),

    /** Solicita o link de recuperação de senha (resposta neutra). */
    esqueciSenha: (email: string) =>
      request<OperacaoTokenResponse>('/auth/esqueci-senha', {
        method: 'POST',
        body: JSON.stringify({ email }),
      }),

    /** Redefine a senha usando o token recebido por e-mail. */
    resetarSenha: (token: string, nova_senha: string) =>
      request<{ mensagem: string }>('/auth/resetar-senha', {
        method: 'POST',
        body: JSON.stringify({ token, nova_senha }),
      }),

    /** Define a senha inicial a partir de um convite. */
    aceitarConvite: (token: string, nova_senha: string) =>
      request<{ mensagem: string }>('/auth/aceitar-convite', {
        method: 'POST',
        body: JSON.stringify({ token, nova_senha }),
      }),

    /** Cria um novo workspace (empresa) + primeiro administrador. */
    onboarding: (dados: OnboardingPayload) =>
      request<Usuario>('/auth/onboarding', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
  },

  /** Gerenciamento de usuários (listagem paginada, CRUD e ativação/desativação). */
  usuarios: {
    /** Lista usuários com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Usuario>>(`/usuarios/${queryString(params)}`),
    /** Retorna o próprio usuário logado via rota de usuários. */
    me: () => request<Usuario>('/usuarios/me'),
    /** Atualiza os campos que o próprio usuário pode editar. */
    updateMe: (dados: UsuarioSelfUpdatePayload) =>
      request<Usuario>('/usuarios/me', {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Marca o treinamento guiado do primeiro acesso como concluído. */
    concluirTreinamento: () =>
      request<Usuario>('/usuarios/me/treinamento-concluido', { method: 'POST' }),
    /** Cria um novo usuário (ação administrativa). */
    create: (dados: UsuarioCreatePayload) =>
      request<Usuario>('/usuarios/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Convida um usuário: cria a conta e envia o link para definir a senha. */
    convidar: (dados: ConvitePayload) =>
      request<ConviteResponse>('/usuarios/convite', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza um usuário pelo identificador. */
    update: (id: number, dados: UsuarioUpdatePayload) =>
      request<Usuario>(`/usuarios/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Reativa o acesso de um usuário. */
    ativar: (id: number) =>
      request<Usuario>(`/usuarios/${id}/ativar`, { method: 'POST' }),
    /** Suspende o acesso de um usuário sem excluí-lo. */
    desativar: (id: number) =>
      request<Usuario>(`/usuarios/${id}/desativar`, { method: 'POST' }),
    /** Remove um usuário definitivamente. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/usuarios/${id}`, { method: 'DELETE' }),
  },

  /** Empresas/workspaces: gestão restrita a administradores internos Focus. */
  empresas: {
    /** Empresa do usuário logado. */
    minha: () => request<Empresa>('/empresas/minha'),
    /** Lista todas as empresas (Focus ADMIN). */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Empresa>>(`/empresas/${queryString(params)}`),
    /** Consulta uma empresa pelo id (Focus ADMIN). */
    obter: (id: number) => request<Empresa>(`/empresas/${id}`),
    /** Cria uma empresa (Focus ADMIN). */
    create: (dados: EmpresaPayload) =>
      request<Empresa>('/empresas/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza os dados cadastrais de uma empresa (Focus ADMIN). */
    update: (id: number, dados: Partial<EmpresaPayload>) =>
      request<Empresa>(`/empresas/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Exclui uma empresa sem usuários vinculados (Focus ADMIN). */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/empresas/${id}`, { method: 'DELETE' }),
  },

  /** Vínculo de contas sem empresa (convite ou criação de workspace). */
  onboarding: {
    /** Pede entrada na empresa do código informado (notifica os admins). */
    solicitarEntrada: (dados: SolicitacaoPayload) =>
      request<SolicitacaoEntrada>('/onboarding/solicitar-entrada', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Cria o próprio workspace e vincula o usuário como administrador. */
    criarWorkspace: (dados: EmpresaPayload) =>
      request<Empresa>('/onboarding/criar-workspace', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
  },

  /** Solicitações de entrada nas empresas (visão do administrador). */
  solicitacoesEntrada: {
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<SolicitacaoEntrada>>(`/solicitacoes-entrada/${queryString(params)}`),
    decidir: (id: number, status: 'APROVADA' | 'RECUSADA') =>
      request<SolicitacaoEntrada>(`/solicitacoes-entrada/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
  },

  /** Setores da empresa usados para organizar usuários e itens. */
  setores: {
    /** Lista setores com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Setor>>(`/setores/${queryString(params)}`),
    /** Cria um novo setor. */
    create: (dados: SetorPayload) =>
      request<Setor>('/setores/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um setor. */
    update: (id: number, dados: Partial<SetorPayload>) =>
      request<Setor>(`/setores/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove um setor. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/setores/${id}`, { method: 'DELETE' }),
  },

  /** Indicadores consolidados exibidos na tela inicial. */
  dashboard: {
    /** Busca o resumo com contadores e próximas reuniões. */
    resumo: () => request<DashboardResumo>('/dashboard/resumo'),
  },

  /** Busca global por termo em todos os recursos indexados. */
  busca: (termo: string) =>
    request<RespostaBusca>(`/busca/${queryString({ q: termo })}`),

  /** Arquivos enviados, incluindo upload multipart e download binário. */
  arquivos: {
    /** Lista arquivos com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Arquivo>>(`/arquivos/${queryString(params)}`),

    /** Retorna totais agregados de arquivos, tamanho e contagens por categoria/pasta. */
    estatisticas: () => request<ArquivoEstatisticas>('/arquivos/estatisticas'),

    /** Envia um arquivo via FormData, associando categoria e pasta opcionais. */
    upload: (arquivo: File, titulo: string, categoriaId?: number, pastaId?: number) => {
      const form = new FormData()
      form.append('arquivo', arquivo)
      form.append('titulo', titulo)
      if (categoriaId) form.append('categoria_id', String(categoriaId))
      if (pastaId) form.append('pasta_id', String(pastaId))
      return request<Arquivo>('/arquivos/upload', { method: 'POST', body: form })
    },

    /** Baixa o conteúdo binário do arquivo. */
    download: (id: number) => requestBlob(`/arquivos/${id}/download`),

    /** Atualiza metadados do arquivo (título, categoria e pasta). */
    update: (id: number, dados: { titulo?: string; categoria_id?: number | null; pasta_id?: number | null }) =>
      request<Arquivo>(`/arquivos/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),

    /** Remove um arquivo. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/arquivos/${id}`, { method: 'DELETE' }),
  },

  /** Categorias usadas para classificar arquivos. */
  categorias: {
    /** Lista categorias com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Categoria>>(`/categorias/${queryString(params)}`),
    /** Cria uma nova categoria. */
    create: (dados: { nome: string; descricao?: string | null }) =>
      request<Categoria>('/categorias/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente uma categoria (somente administradores). */
    update: (id: number, dados: { nome?: string; descricao?: string | null }) =>
      request<Categoria>(`/categorias/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove uma categoria definitivamente (somente administradores). */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/categorias/${id}`, { method: 'DELETE' }),
  },

  /** Pastas hierárquicas usadas para organizar arquivos. */
  pastas: {
    /** Lista pastas com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Pasta>>(`/pastas/${queryString(params)}`),
    /** Cria uma pasta, opcionalmente vinculada a uma pasta pai. */
    create: (dados: { nome: string; descricao?: string | null; pasta_pai_id?: number | null }) =>
      request<Pasta>('/pastas/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente uma pasta (somente administradores). */
    update: (
      id: number,
      dados: { nome?: string; descricao?: string | null; pasta_pai_id?: number | null },
    ) =>
      request<Pasta>(`/pastas/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove uma pasta definitivamente (somente administradores). */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/pastas/${id}`, { method: 'DELETE' }),
  },

  /** Links úteis compartilhados pela equipe. */
  links: {
    /** Lista links com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Link>>(`/links/${queryString(params)}`),
    /** Cria um novo link. */
    create: (dados: LinkPayload) =>
      request<Link>('/links/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um link (quem criou ou administrador). */
    update: (id: number, dados: LinkPayload) =>
      request<Link>(`/links/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove um link. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/links/${id}`, { method: 'DELETE' }),
  },

  /** Itens de backlog (features, bugs, melhorias etc.). */
  backlog: {
    /** Lista itens com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<BacklogItem>>(`/backlog/${queryString(params)}`),
    /** Cria um item de backlog. */
    create: (dados: BacklogPayload) =>
      request<BacklogItem>('/backlog/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um item de backlog. */
    update: (id: number, dados: Partial<BacklogPayload>) =>
      request<BacklogItem>(`/backlog/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Altera somente o status do item (atalho para kanban/listas). */
    status: (id: number, status: string) =>
      request<BacklogItem>(`/backlog/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    /** Remove um item de backlog. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/backlog/${id}`, { method: 'DELETE' }),
  },

  /** Configuração da categoria Sessões: tipos, etapas, campos e sessões. */
  backlogConfig: {
    tipos: {
      list: () => request<BacklogTipoConfig[]>('/backlog-config/tipos'),
      create: (dados: { nome: string; cor?: string | null; ordem?: number; ativo?: boolean }) =>
        request<BacklogTipoConfig>('/backlog-config/tipos', {
          method: 'POST',
          body: JSON.stringify(dados),
        }),
      update: (
        id: number,
        dados: Partial<{ nome: string; cor: string | null; ordem: number; ativo: boolean }>,
      ) =>
        request<BacklogTipoConfig>(`/backlog-config/tipos/${id}`, {
          method: 'PATCH',
          body: JSON.stringify(dados),
        }),
      remove: (id: number) =>
        request<{ mensagem: string }>(`/backlog-config/tipos/${id}`, { method: 'DELETE' }),
    },
    etapas: {
      list: () => request<BacklogEtapaConfig[]>('/backlog-config/etapas'),
      create: (dados: { nome: string; cor?: string | null; ordem?: number; ativo?: boolean }) =>
        request<BacklogEtapaConfig>('/backlog-config/etapas', {
          method: 'POST',
          body: JSON.stringify(dados),
        }),
      update: (
        id: number,
        dados: Partial<{ nome: string; cor: string | null; ordem: number; ativo: boolean }>,
      ) =>
        request<BacklogEtapaConfig>(`/backlog-config/etapas/${id}`, {
          method: 'PATCH',
          body: JSON.stringify(dados),
        }),
      remove: (id: number) =>
        request<{ mensagem: string }>(`/backlog-config/etapas/${id}`, { method: 'DELETE' }),
    },
    campos: {
      list: () => request<BacklogCampoConfig[]>('/backlog-config/campos'),
      create: (dados: {
        nome: string
        tipo_campo?: TipoCampoBacklog
        opcoes?: string[] | null
        obrigatorio?: boolean
        ordem?: number
        ativo?: boolean
      }) =>
        request<BacklogCampoConfig>('/backlog-config/campos', {
          method: 'POST',
          body: JSON.stringify(dados),
        }),
      update: (
        id: number,
        dados: Partial<{
          nome: string
          tipo_campo: TipoCampoBacklog
          opcoes: string[] | null
          obrigatorio: boolean
          ordem: number
          ativo: boolean
        }>,
      ) =>
        request<BacklogCampoConfig>(`/backlog-config/campos/${id}`, {
          method: 'PATCH',
          body: JSON.stringify(dados),
        }),
      remove: (id: number) =>
        request<{ mensagem: string }>(`/backlog-config/campos/${id}`, { method: 'DELETE' }),
    },
    sessoes: {
      list: () => request<BacklogSessao[]>('/backlog-config/sessoes'),
      create: (dados: { nome: string; descricao?: string | null; ordem?: number; ativa?: boolean }) =>
        request<BacklogSessao>('/backlog-config/sessoes', {
          method: 'POST',
          body: JSON.stringify(dados),
        }),
      update: (
        id: number,
        dados: Partial<{ nome: string; descricao: string | null; ordem: number; ativa: boolean }>,
      ) =>
        request<BacklogSessao>(`/backlog-config/sessoes/${id}`, {
          method: 'PATCH',
          body: JSON.stringify(dados),
        }),
      remove: (id: number) =>
        request<{ mensagem: string }>(`/backlog-config/sessoes/${id}`, { method: 'DELETE' }),
    },
  },

  /** Reuniões da agenda, incluindo participantes. */
  reunioes: {
    /** Lista reuniões com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Reuniao>>(`/reunioes/${queryString(params)}`),
    /** Cria uma reunião com horário e participantes. */
    create: (dados: ReuniaoPayload) =>
      request<Reuniao>('/reunioes/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente uma reunião. */
    update: (id: number, dados: Partial<ReuniaoPayload>) =>
      request<Reuniao>(`/reunioes/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove uma reunião. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/reunioes/${id}`, { method: 'DELETE' }),
  },

  /** Tarefas pessoais do usuário logado. */
  tarefas: {
    /** Lista as tarefas do próprio usuário. */
    minhas: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<TarefaPessoal>>(`/tarefas-pessoais/minhas${queryString(params)}`),
    /** Cria uma tarefa pessoal. */
    create: (dados: TarefaPayload) =>
      request<TarefaPessoal>('/tarefas-pessoais/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente uma tarefa pessoal (título, descrição, prazo, status). */
    update: (id: number, dados: Partial<TarefaPayload>) =>
      request<TarefaPessoal>(`/tarefas-pessoais/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Altera somente o status da tarefa. */
    status: (id: number, status: TarefaPessoal['status']) =>
      request<TarefaPessoal>(`/tarefas-pessoais/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    /** Remove uma tarefa pessoal. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/tarefas-pessoais/${id}`, { method: 'DELETE' }),
  },

  /** Mensalidades de clientes e seus indicadores financeiros. */
  mensalidades: {
    /** Lista mensalidades com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Mensalidade>>(`/mensalidades/${queryString(params)}`),
    /** Cria uma nova mensalidade. */
    create: (dados: MensalidadePayload) =>
      request<Mensalidade>('/mensalidades/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente uma mensalidade (cliente, valor, vencimento, status, observação). */
    update: (id: number, dados: Partial<MensalidadePayload> & { data_pagamento?: string | null }) =>
      request<Mensalidade>(`/mensalidades/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Marca a mensalidade como paga, aceitando data e observação opcionais. */
    pagar: (
      id: number,
      data_pagamento?: string | null,
      observacao?: string | null,
    ) =>
      request<Mensalidade>(`/mensalidades/${id}/pagar`, {
        method: 'PATCH',
        body: JSON.stringify({
          data_pagamento: data_pagamento ?? null,
          observacao: observacao ?? null,
        }),
      }),
    /** Busca o resumo financeiro (pendentes, pagas, atrasadas e valores). */
    resumo: () => request<MensalidadeResumo>('/mensalidades/resumo'),
    /** Remove uma mensalidade. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/mensalidades/${id}`, { method: 'DELETE' }),
  },

  /** Chatbots de IA, incluindo histórico, playground, versões e avaliação. */
  chatbots: {
    /** Lista chatbots com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Chatbot>>(`/chatbots/${queryString(params)}`),
    /** Cria um novo chatbot. */
    create: (dados: ChatbotPayload) =>
      request<Chatbot>('/chatbots/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um chatbot. */
    update: (id: number, dados: Partial<ChatbotPayload>) =>
      request<Chatbot>(`/chatbots/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove um chatbot. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/chatbots/${id}`, { method: 'DELETE' }),
    /** Lista o histórico de mensagens de um chatbot (por canal). */
    mensagens: (id: number, params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<ChatMensagem>>(`/chatbots/${id}/mensagens${queryString(params)}`),
    /** Envia uma mensagem e devolve a resposta gerada pelo chatbot. */
    enviar: (id: number, conteudo: string, canal: CanalMensagem = 'PRODUCAO') =>
      request<ChatResposta>(`/chatbots/${id}/mensagens${queryString({ canal })}`, {
        method: 'POST',
        body: JSON.stringify({ conteudo }),
      }),
    /** Limpa as mensagens de um canal (playground ou produção). */
    limpar: (id: number, canal: CanalMensagem = 'PRODUCAO') =>
      request<{ mensagem: string; removidas: number }>(
        `/chatbots/${id}/mensagens${queryString({ canal })}`,
        { method: 'DELETE' },
      ),
    /** Avalia (👍/👎/neutro) ou limpa a avaliação de uma resposta. */
    avaliarMensagem: (mensagemId: number, avaliacao: -1 | 0 | 1 | null) =>
      request<ChatMensagem>(`/chatbots/mensagens/${mensagemId}/avaliacao`, {
        method: 'PATCH',
        body: JSON.stringify({ avaliacao }),
      }),
    /** Lista os snapshots de configuração do chatbot. */
    versoes: (id: number) => request<ChatbotVersao[]>(`/chatbots/${id}/versoes`),
    /** Congela a configuração atual em uma nova versão. */
    criarVersao: (id: number) =>
      request<ChatbotVersao>(`/chatbots/${id}/versoes`, { method: 'POST' }),
    /** Reaplica a configuração de uma versão anterior. */
    restaurarVersao: (id: number, versaoId: number) =>
      request<Chatbot>(`/chatbots/${id}/versoes/${versaoId}/restaurar`, { method: 'POST' }),
    /** Marca uma versão como publicada/vigente. */
    publicarVersao: (id: number, versaoId: number) =>
      request<ChatbotVersao>(`/chatbots/${id}/versoes/${versaoId}/publicar`, {
        method: 'POST',
      }),
    /** Lista a trilha de auditoria do chatbot (somente ADMIN). */
    atividade: (id: number, params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Auditoria>>(`/chatbots/${id}/atividade${queryString(params)}`),
  },

  /** Ambiente de avaliação: suítes, cenários, execução e resultados. */
  avaliacao: {
    /** Lista as suítes de teste de um chatbot. */
    suites: (chatbotId: number) =>
      request<TestSuite[]>(`/avaliacao/chatbots/${chatbotId}/suites`),
    /** Cria uma suíte de teste. */
    criarSuite: (chatbotId: number, dados: TestSuitePayload) =>
      request<TestSuite>(`/avaliacao/chatbots/${chatbotId}/suites`, {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza nome/descrição de uma suíte. */
    atualizarSuite: (suiteId: number, dados: Partial<TestSuitePayload>) =>
      request<TestSuite>(`/avaliacao/suites/${suiteId}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove uma suíte (e seus cenários/execuções). */
    removerSuite: (suiteId: number) =>
      request<{ mensagem: string }>(`/avaliacao/suites/${suiteId}`, { method: 'DELETE' }),
    /** Lista os cenários de uma suíte. */
    cenarios: (suiteId: number) =>
      request<TestCenario[]>(`/avaliacao/suites/${suiteId}/cenarios`),
    /** Adiciona um cenário com expectativas à suíte. */
    criarCenario: (suiteId: number, dados: TestCenarioPayload) =>
      request<TestCenario>(`/avaliacao/suites/${suiteId}/cenarios`, {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um cenário. */
    atualizarCenario: (cenarioId: number, dados: Partial<TestCenarioPayload>) =>
      request<TestCenario>(`/avaliacao/cenarios/${cenarioId}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove um cenário. */
    removerCenario: (cenarioId: number) =>
      request<{ mensagem: string }>(`/avaliacao/cenarios/${cenarioId}`, {
        method: 'DELETE',
      }),
    /** Executa todos os cenários da suíte contra a configuração atual do bot. */
    executar: (suiteId: number) =>
      request<ExecucaoAvaliacao>(`/avaliacao/suites/${suiteId}/executar`, {
        method: 'POST',
      }),
    /** Lista as execuções da suíte. */
    execucoes: (suiteId: number) =>
      request<ExecucaoAvaliacaoResumo[]>(`/avaliacao/suites/${suiteId}/execucoes`),
    /** Detalha uma execução com os resultados por cenário. */
    execucao: (execucaoId: number) =>
      request<ExecucaoAvaliacao>(`/avaliacao/execucoes/${execucaoId}`),
  },

  /** Notebooks/documentação interna organizados por grupo. */
  notebooks: {
    /** Lista notebooks com filtros e paginação opcionais. */
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Notebook>>(`/notebooks/${queryString(params)}`),
    /** Cria um novo notebook. */
    create: (dados: NotebookPayload) =>
      request<Notebook>('/notebooks/', {
        method: 'POST',
        body: JSON.stringify(dados),
      }),
    /** Atualiza parcialmente um notebook. */
    update: (id: number, dados: Partial<NotebookPayload>) =>
      request<Notebook>(`/notebooks/${id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
    /** Remove um notebook. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/notebooks/${id}`, { method: 'DELETE' }),
  },

  /** Notificações do usuário logado. */
  notificacoes: {
    /** Lista as notificações do próprio usuário. */
    minhas: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Notificacao>>(`/notificacoes/minhas${queryString(params)}`),
    /** Retorna a contagem de notificações não lidas sem depender de paginação. */
    contador: () => request<{ nao_lidas: number }>('/notificacoes/contador'),
    /** Marca uma notificação como lida. */
    ler: (id: number) =>
      request<Notificacao>(`/notificacoes/${id}/ler`, { method: 'PATCH' }),
    /** Marca todas as notificações como lidas. */
    lerTodas: () =>
      request<{ mensagem: string }>('/notificacoes/ler-todas', { method: 'PATCH' }),
    /** Remove uma notificação. */
    remove: (id: number) =>
      request<{ mensagem: string }>(`/notificacoes/${id}`, { method: 'DELETE' }),
  },

  /** Planos comerciais (catálogo e administração Focus). */
  planos: {
    list: (incluirInternos = false) =>
      request<Plano[]>(
        `/planos/${queryString({ incluir_internos: incluirInternos || undefined })}`,
      ),
    create: (dados: PlanoPayload) =>
      request<Plano>('/planos/', { method: 'POST', body: JSON.stringify(dados) }),
    update: (id: number, dados: Partial<PlanoPayload>) =>
      request<Plano>(`/planos/${id}`, { method: 'PATCH', body: JSON.stringify(dados) }),
  },

  /** Assinatura da empresa (trial de 14 dias, plano e uso). */
  assinatura: {
    minha: () => request<Assinatura>('/assinatura/minha'),
    assinar: (plano_id: number) =>
      request<Assinatura>('/assinatura/assinar', {
        method: 'POST',
        body: JSON.stringify({ plano_id }),
      }),
    daEmpresa: (empresa_id: number) =>
      request<Assinatura>(`/assinatura/empresa/${empresa_id}`),
    atualizar: (empresa_id: number, dados: AssinaturaAdminPayload) =>
      request<Assinatura>(`/assinatura/empresa/${empresa_id}`, {
        method: 'PATCH',
        body: JSON.stringify(dados),
      }),
  },

  /** Auditoria (trilha básica) - acesso interno Focus. */
  auditoria: {
    list: (params?: Record<string, string | number | boolean | null | undefined>) =>
      request<Page<Auditoria>>(`/auditoria/${queryString(params)}`),
  },
}
