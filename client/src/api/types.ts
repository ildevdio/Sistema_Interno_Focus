/**
 * Tipos compartilhados entre a interface e a API.
 * Mantemos os nomes dos campos iguais aos schemas do backend para evitar
 * conversões desnecessárias e deixar o contrato explícito.
 */

export type Perfil = 'ADMIN' | 'MEMBRO'
export type TipoAcesso = 'FOCUS' | 'CLIENTE'
export type ModuloAcesso =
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
export type StatusBacklog = 'PENDENTE' | 'EM_ANDAMENTO' | 'CONCLUIDO'
export type PrioridadeBacklog = 'BAIXA' | 'MEDIA' | 'ALTA'
export type TipoBacklog = 'FEATURE' | 'BUG' | 'MELHORIA' | 'INFRA' | 'OUTRO'
export type StatusTarefa = 'PENDENTE' | 'EM_ANDAMENTO' | 'CONCLUIDA'
export type StatusMensalidade = 'PENDENTE' | 'PAGO' | 'ATRASADO'
export type StatusChatbot = 'ACTIVE' | 'ONLINE' | 'IDLE' | 'OFFLINE'
export type PapelMensagem = 'USER' | 'ASSISTANT'
export type ProvedorIA = 'simulado' | 'openai_compativel'
export type CanalMensagem = 'PRODUCAO' | 'PLAYGROUND'
export type TipoNotificacao = 'INFO' | 'ALERTA' | 'SUCESSO' | 'REUNIAO' | 'TAREFA' | 'FINANCEIRO'

/** Envelope padrão das listagens paginadas do backend. */
export interface Page<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

/** Resposta do login/refresh com os dois tokens JWT. */
export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface Usuario {
  id: number
  nome_completo: string
  email: string
  cargo: string | null
  perfil: Perfil
  tipo_acesso: TipoAcesso
  modulos_permitidos: ModuloAcesso[] | null
  empresa_id: number | null
  ativo: boolean
  deve_trocar_senha: boolean
  onboarding_concluido: boolean
  data_cadastro: string
  setor_id: number | null
}

/** Resposta de operações que geram link de convite/reset. */
export interface OperacaoTokenResponse {
  mensagem: string
  email_enviado: boolean
  link: string | null
}

/** Payload do convite de um novo usuário (sem senha inicial). */
export interface ConvitePayload {
  nome_completo: string
  email: string
  cargo?: string | null
  perfil?: Perfil
  tipo_acesso?: TipoAcesso
  modulos_permitidos?: ModuloAcesso[] | null
  empresa_id?: number | null
  setor_id?: number | null
}

export interface ConviteResponse {
  usuario: Usuario
  email_enviado: boolean
  link: string | null
}

/** Cadastro self-service de um novo workspace + primeiro administrador. */
export interface OnboardingPayload {
  empresa_nome: string
  nome_completo: string
  email: string
  senha: string
}

export interface Empresa {
  id: number
  nome: string
  slug: string | null
  cnpj: string | null
  slogan: string | null
  cep: string | null
  logradouro: string | null
  numero: string | null
  bairro: string | null
  cidade: string | null
  estado: string | null
  ativo: boolean
  data_criacao: string | null
}

export interface EmpresaPayload {
  nome: string
  cnpj?: string | null
  slogan?: string | null
  cep?: string | null
  logradouro?: string | null
  numero?: string | null
  bairro?: string | null
  cidade?: string | null
  estado?: string | null
  ativo?: boolean
}

export interface UsuarioResumo {
  id: number
  nome_completo: string
  email: string
  perfil: Perfil
  tipo_acesso: TipoAcesso
}

export interface UsuarioCreatePayload {
  nome_completo: string
  email: string
  senha: string
  cargo?: string | null
  perfil?: Perfil
  tipo_acesso?: TipoAcesso
  modulos_permitidos?: ModuloAcesso[] | null
  empresa_id?: number | null
  setor_id?: number | null
}

export interface UsuarioUpdatePayload {
  nome_completo?: string
  email?: string
  cargo?: string | null
  perfil?: Perfil
  tipo_acesso?: TipoAcesso
  modulos_permitidos?: ModuloAcesso[] | null
  empresa_id?: number | null
  setor_id?: number | null
  ativo?: boolean
}

export interface UsuarioSelfUpdatePayload {
  nome_completo?: string
  cargo?: string | null
}

export interface Setor {
  id: number
  nome: string
  descricao: string | null
  status: 'ATIVO' | 'INATIVO'
  data_criacao: string
}

export interface SetorPayload {
  nome: string
  descricao?: string | null
  status?: 'ATIVO' | 'INATIVO'
}

export interface BacklogItem {
  id: number
  titulo: string
  descricao: string | null
  tipo: string
  prioridade: PrioridadeBacklog
  status: string
  sessao_id: number | null
  campos_extras: Record<string, unknown> | null
  data_criacao: string
  setor_id: number | null
  autor_id: number
}

export interface BacklogPayload {
  titulo: string
  descricao?: string | null
  tipo: string
  prioridade?: PrioridadeBacklog
  status?: string
  setor_id?: number | null
  sessao_id?: number | null
  campos_extras?: Record<string, unknown> | null
}

/** Tipo de item configurável da categoria Sessões. */
export interface BacklogTipoConfig {
  id: number
  nome: string
  cor: string | null
  ordem: number
  ativo: boolean
}

/** Etapa (coluna do kanban) configurável. */
export interface BacklogEtapaConfig {
  id: number
  nome: string
  cor: string | null
  ordem: number
  ativo: boolean
}

/** Tipo aceito por um campo extra do formulário de item. */
export type TipoCampoBacklog = 'TEXTO' | 'NUMERO' | 'DATA' | 'SELECAO' | 'CHECKBOX'

/** Campo extra configurável do formulário de item. */
export interface BacklogCampoConfig {
  id: number
  nome: string
  tipo_campo: TipoCampoBacklog
  opcoes: string[] | null
  obrigatorio: boolean
  ordem: number
  ativo: boolean
}

/** Sessão kanban nomeada, exibida como aba na categoria Sessões. */
export interface BacklogSessao {
  id: number
  nome: string
  descricao: string | null
  ordem: number
  ativa: boolean
  data_criacao: string | null
  criador_id: number
  total_itens: number
}

export interface Arquivo {
  id: number
  titulo: string
  caminho_arquivo: string
  tipo_mime: string
  categoria: string | null
  categoria_id: number | null
  pasta_id: number | null
  tamanho_bytes: number
  data_upload: string
  usuario_id: number
}

export interface ArquivoEstatisticas {
  total: number
  tamanho_bytes: number
  por_categoria: Record<string, number>
  por_pasta: Record<string, number>
}

export interface Categoria {
  id: number
  nome: string
  descricao: string | null
  data_criacao: string
}

export interface Pasta {
  id: number
  nome: string
  descricao: string | null
  pasta_pai_id: number | null
  data_criacao: string
}

export interface Link {
  id: number
  titulo: string
  url: string
  descricao: string | null
  categoria: string | null
  data_criacao: string
  usuario_id: number
}

export interface LinkPayload {
  titulo: string
  url: string
  descricao?: string | null
  categoria?: string | null
}

export interface Reuniao {
  id: number
  titulo: string
  descricao: string | null
  data_hora_inicio: string
  data_hora_fim: string
  link_reuniao: string | null
  criador_id: number
  participantes: UsuarioResumo[]
}

export interface ReuniaoPayload {
  titulo: string
  descricao?: string | null
  data_hora_inicio: string
  data_hora_fim: string
  link_reuniao?: string | null
  participantes_ids?: number[]
}

export interface TarefaPessoal {
  id: number
  titulo: string
  descricao: string | null
  data_limite: string | null
  status: StatusTarefa
  usuario_id: number
}

export interface TarefaPayload {
  titulo: string
  descricao?: string | null
  data_limite?: string | null
  status?: StatusTarefa
}

export interface Mensalidade {
  id: number
  nome_cliente: string
  valor: number
  data_vencimento: string
  data_pagamento: string | null
  status_pagamento: StatusMensalidade
  observacao: string | null
}

export interface MensalidadePayload {
  nome_cliente: string
  valor: number
  data_vencimento: string
  status_pagamento?: StatusMensalidade
  observacao?: string | null
}

export interface MensalidadeResumo {
  total: number
  pendentes: number
  pagas: number
  atrasadas: number
  valor_total_pendente: number
  valor_total_recebido: number
}

export interface Chatbot {
  id: number
  nome: string
  descricao: string | null
  versao: string
  status: StatusChatbot
  modelo: string
  provedor: ProvedorIA
  system_prompt: string | null
  temperatura: number
  top_p: number
  max_tokens: number
  data_criacao: string
  criador_id: number
}

export interface ChatbotPayload {
  nome: string
  descricao?: string | null
  versao?: string
  status?: StatusChatbot
  modelo?: string
  provedor?: ProvedorIA
  system_prompt?: string | null
  temperatura?: number
  top_p?: number
  max_tokens?: number
}

export interface ChatbotVersao {
  id: number
  chatbot_id: number
  numero: number
  config: Record<string, unknown>
  publicada: boolean
  criada_em: string
  criada_por_id: number | null
}

export interface ChatMensagem {
  id: number
  chatbot_id: number
  usuario_id: number
  usuario_nome?: string | null
  papel: PapelMensagem
  conteudo: string
  canal: CanalMensagem
  avaliacao: number | null
  latencia_ms: number | null
  tokens_usados: number | null
  criado_em: string
}

export interface ChatResposta {
  mensagem_usuario: ChatMensagem
  resposta: ChatMensagem
}

/** Critérios objetivos de aprovação de um cenário de teste. */
export interface ExpectativasCenario {
  contem: string[]
  nao_contem: string[]
  minimo_caracteres: number
}

export interface TestCenario {
  id: number
  suite_id: number
  nome: string
  entrada: string
  expectativas: Partial<ExpectativasCenario>
  criado_em: string
}

export interface TestCenarioPayload {
  nome: string
  entrada: string
  expectativas?: Partial<ExpectativasCenario>
}

export interface TestSuite {
  id: number
  chatbot_id: number
  nome: string
  descricao: string | null
  criada_em: string
  criador_id: number
  total_cenarios: number
}

export interface TestSuitePayload {
  nome: string
  descricao?: string | null
}

export interface ResultadoCenario {
  id: number
  execucao_id: number
  cenario_id: number
  entrada: string
  resposta: string
  aprovado: boolean
  detalhes: { falhas?: string[] } | null
  latencia_ms: number | null
}

export interface ExecucaoAvaliacaoResumo {
  id: number
  suite_id: number
  chatbot_id: number
  versao_bot: string | null
  status: string
  total: number
  aprovados: number
  criada_em: string
  finalizada_em: string | null
  criador_id: number
}

export interface ExecucaoAvaliacao extends ExecucaoAvaliacaoResumo {
  resultados: ResultadoCenario[]
}

export interface Notebook {
  id: number
  grupo: string
  titulo: string
  subtitulo: string | null
  conteudo: string
  tags: string | null
  data_criacao: string
  data_atualizacao: string
  autor_id: number
}

export interface NotebookPayload {
  grupo?: string
  titulo: string
  subtitulo?: string | null
  conteudo: string
  tags?: string | null
}

export interface Notificacao {
  id: number
  titulo: string
  mensagem: string
  tipo: TipoNotificacao
  link: string | null
  lida: boolean
  data_criacao: string
  usuario_id: number
}

export interface NotificacaoPayload {
  usuario_id: number
  titulo: string
  mensagem: string
  tipo?: TipoNotificacao
  link?: string | null
}

export interface Auditoria {
  id: number
  usuario_id: number | null
  usuario_nome: string | null
  chatbot_id?: number | null
  acao: string
  entidade: string
  entidade_id: number | null
  detalhes: string | null
  ip: string | null
  criado_em: string
}

export interface ReuniaoResumo {
  id: number
  titulo: string
  data_hora_inicio: string
}

export interface DashboardResumo {
  usuarios_ativos: number
  setores_ativos: number
  arquivos: number
  itens_backlog: number
  itens_backlog_pendentes: number
  mensalidades_pendentes: number
  mensalidades_valor_pendente: number
  tarefas_pendentes: number
  reunioes_hoje: number
  chatbots_ativos: number
  notebooks: number
  notificacoes_nao_lidas: number
  proximas_reunioes: ReuniaoResumo[]
}

export interface ResultadoBusca {
  tipo: string
  id: number
  titulo: string
  descricao: string | null
  extra: string | null
}

export interface RespostaBusca {
  termo: string
  total: number
  resultados: ResultadoBusca[]
}


export interface Plano {
  id: number
  nome: string
  descricao: string | null
  preco_mensal: number | string
  max_usuarios: number
  max_storage_mb: number
  interno: boolean
  ordem: number
  ativo: boolean
}

export interface PlanoPayload {
  nome: string
  descricao?: string | null
  preco_mensal?: number
  max_usuarios?: number
  max_storage_mb?: number
  interno?: boolean
  ordem?: number
  ativo?: boolean
}

export interface Assinatura {
  id: number
  empresa_id: number
  empresa_nome: string | null
  plano: Plano
  status: string
  status_efetivo: string
  trial_fim: string | null
  periodo_fim: string | null
  dias_restantes_trial: number | null
  uso: { usuarios: number; storage_bytes: number }
}

export interface AssinaturaAdminPayload {
  plano_id?: number
  status?: 'TRIAL' | 'ATIVA' | 'PENDENTE' | 'VENCIDA' | 'SUSPENSA' | 'CANCELADA'
  trial_fim?: string | null
  periodo_fim?: string | null
}


/** Cadastro self-service de uma conta (sem empresa). */
export interface CadastroPayload {
  nome_completo: string
  email: string
  senha: string
}

/** Solicitação de entrada em uma empresa pelo código (slug). */
export interface SolicitacaoEntrada {
  id: number
  empresa_id: number
  empresa_nome: string | null
  usuario_id: number
  usuario_nome: string | null
  usuario_email: string | null
  status: string
  mensagem: string | null
  criado_em: string | null
  respondido_em: string | null
}

export interface SolicitacaoPayload {
  codigo: string
  mensagem?: string | null
}
