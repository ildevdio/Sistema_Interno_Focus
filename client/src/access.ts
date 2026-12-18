export type { ModuloAcesso, Perfil, TipoAcesso, Usuario } from './api/types'
import type { ModuloAcesso, TipoAcesso, Usuario } from './api/types'

export const TODOS_MODULOS: ModuloAcesso[] = [
  'home', 'files', 'calendar', 'empresas', 'mensalidades', 'backlogs', 'notebooks', 'chatbots', 'team', 'audit',
]

const MODULOS_INTERNOS_FOCUS: ModuloAcesso[] = ['empresas', 'mensalidades', 'audit']

// Módulos exclusivos de empresas clientes: o time interno Focus não os usa.
const MODULOS_SO_CLIENTE: ModuloAcesso[] = ['assinatura']

export function modulosEfetivos(usuario: Pick<Usuario, 'perfil' | 'tipo_acesso' | 'modulos_permitidos'>): ModuloAcesso[] {
  const tipo = usuario.tipo_acesso ?? 'FOCUS'
  const perfil = usuario.perfil
  let mods: ModuloAcesso[]

  if (usuario.modulos_permitidos && usuario.modulos_permitidos.length > 0) {
    const set = new Set<ModuloAcesso>(usuario.modulos_permitidos)
    set.add('home')
    mods = Array.from(set)
  } else if (perfil === 'ADMIN' && tipo === 'FOCUS') {
    mods = [...TODOS_MODULOS]
  } else if (perfil === 'ADMIN') {
    mods = ['home', 'files', 'calendar', 'assinatura', 'backlogs', 'notebooks', 'chatbots', 'team']
  } else {
    mods = ['home', 'files', 'calendar', 'backlogs', 'notebooks', 'chatbots']
  }

  if (tipo !== 'FOCUS') {
    mods = mods.filter((m) => !MODULOS_INTERNOS_FOCUS.includes(m))
  } else {
    // Assinatura é um módulo de cliente: não aparece para o time interno.
    mods = mods.filter((m) => !MODULOS_SO_CLIENTE.includes(m))
  }
  return mods
}

export function podeAcessarModulo(usuario: Pick<Usuario, 'perfil' | 'tipo_acesso' | 'modulos_permitidos'>, modulo: ModuloAcesso): boolean {
  return modulosEfetivos(usuario).includes(modulo)
}

export function labelTipoAcesso(tipo: TipoAcesso | undefined): string {
  return tipo === 'CLIENTE' ? 'Cliente' : 'Interno Focus'
}
