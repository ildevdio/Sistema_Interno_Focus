import type { ReactNode } from 'react'

interface PageHeaderProps {
  /** Título principal da página. */
  title: string
  /** Texto de apoio exibido abaixo do título. */
  subtitle?: string
  /** Ações (botões, filtros) alinhadas à direita. */
  actions?: ReactNode
}

/** Cabeçalho padrão das páginas internas, com título, subtítulo e ações. */
export default function PageHeader({ title, subtitle, actions }: PageHeaderProps) {
  return (
    <header className="page-head">
      <div className="page-head-texto">
        <h2>{title}</h2>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {actions && <div className="page-head-acoes">{actions}</div>}
    </header>
  )
}
