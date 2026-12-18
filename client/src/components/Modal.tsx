import { useEffect, useId, useRef } from 'react'
import { createPortal } from 'react-dom'
import type { ReactNode } from 'react'
import { IconX } from './icons'

interface ModalProps {
  /** Título exibido no cabeçalho do modal. */
  titulo: string
  /** Fecha o modal ao clicar no X, no backdrop ou pressionar Escape. */
  onClose: () => void
  /** Quando false, o modal não pode ser fechado (ex.: troca de senha obrigatória). */
  fechavel?: boolean
  children: ReactNode
}

/** Seletor dos elementos que podem receber foco dentro do modal. */
const FOCAVEIS =
  'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'

/**
 * Modal genérico usado pelos formulários de criação/edição.
 * O clique no backdrop só fecha quando o alvo é o próprio backdrop, evitando
 * fechar o formulário ao clicar dentro do card.
 *
 * Acessibilidade: foca o primeiro campo ao abrir, prende o Tab dentro do
 * diálogo, fecha com Escape e devolve o foco ao elemento de origem.
 */
export default function Modal({ titulo, onClose, fechavel = true, children }: ModalProps) {
  const cardRef = useRef<HTMLDivElement>(null)
  const tituloId = useId()

  // Guarda o onClose mais recente sem re-executar o efeito a cada render
  // (o callback inline do pai muda de identidade a cada digitação).
  const onCloseRef = useRef(onClose)
  const fechavelRef = useRef(fechavel)
  useEffect(() => {
    onCloseRef.current = onClose
    fechavelRef.current = fechavel
  })

  useEffect(() => {
    const anterior = document.activeElement as HTMLElement | null
    const card = cardRef.current

    // Foca o primeiro campo do formulário (ou o primeiro controle / o card).
    const campo =
      card?.querySelector<HTMLElement>('input, select, textarea') ??
      card?.querySelector<HTMLElement>(FOCAVEIS) ??
      card
    campo?.focus()

    function aoPressionar(evento: KeyboardEvent) {
      if (evento.key === 'Escape') {
        if (fechavelRef.current) onCloseRef.current()
        return
      }
      if (evento.key !== 'Tab' || !card) return

      const itens = Array.from(
        card.querySelectorAll<HTMLElement>(FOCAVEIS),
      ).filter((el) => !el.hasAttribute('disabled'))
      if (itens.length === 0) return

      const primeiro = itens[0]
      const ultimo = itens[itens.length - 1]

      if (evento.shiftKey && document.activeElement === primeiro) {
        evento.preventDefault()
        ultimo.focus()
      } else if (!evento.shiftKey && document.activeElement === ultimo) {
        evento.preventDefault()
        primeiro.focus()
      }
    }

    document.addEventListener('keydown', aoPressionar)
    return () => {
      document.removeEventListener('keydown', aoPressionar)
      anterior?.focus?.()
    }
  }, [])

  return createPortal(
    <div
      className="modal-backdrop"
      onMouseDown={(evento) => {
        if (fechavel && evento.target === evento.currentTarget) onClose()
      }}
    >
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby={tituloId}
        ref={cardRef}
        tabIndex={-1}
      >
        <header className="modal-head">
          <h3 id={tituloId}>{titulo}</h3>
          {fechavel && (
            <button className="icon-btn sm" aria-label="Fechar" onClick={onClose}>
              <IconX size={15} />
            </button>
          )}
        </header>
        <div className="modal-body">{children}</div>
      </div>
    </div>,
    document.body,
  )
}
