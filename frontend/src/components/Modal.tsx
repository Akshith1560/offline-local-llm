// Accessible, reduced-motion-safe modal dialog.
// Renders an inert backdrop over a surface-elevated panel. Closes on backdrop click,
// Escape key, or the onClose callback. No animation — respects prefers-reduced-motion.
import React, { useEffect, useRef } from 'react';

type Props = {
  isOpen: boolean
  onClose: () => void
  title?: React.ReactNode
  children: React.ReactNode
  confirmLabel?: string
  onConfirm?: () => void
  cancelLabel?: string
}

export default function Modal({ isOpen, onClose, title, children, confirmLabel, onConfirm, cancelLabel = 'Cancel' }: Props) {
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEsc);
    const panel = panelRef.current;
    if (panel) panel.focus();
    return () => document.removeEventListener('keydown', handleEsc);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleBackdropClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) onClose();
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby={title ? 'modal-title' : undefined}
      className="fixed inset-0 z-[50] flex items-center justify-center"
      onClick={handleBackdropClick}
    >
      {/* Backdrop: dark canvas, semi-transparent. Instant appearance (reduced-motion safe). */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        aria-hidden="true"
      />
      <div
        ref={panelRef}
        tabIndex={-1}
        className="relative bg-nvidia-surface-elevated text-nvidia-on-dark border border-nvidia-hairline-strong rounded-sm w-full max-w-[480px] m-[24px] flex flex-col p-xxl shadow-none"
      >
        {title && (
          <h2 id="modal-title" className="text-[20px] font-bold leading-[1.25] mb-[16px]">
            {title}
          </h2>
        )}
        <div className="flex-grow overflow-y-auto mb-[24px]">{children}</div>
        <div className="flex flex-col-reverse sm:flex-row sm:justify-end gap-[8px] pt-[16px]">
          {cancelLabel && (
            <button
              type="button"
              onClick={onClose}
              className="font-sans text-[16px] font-bold leading-[1.25] bg-transparent text-nvidia-on-dark border border-nvidia-hairline-strong px-[24px] py-[11px] h-[44px] rounded-sm hover:bg-nvidia-surface-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green transition-colors duration-100"
            >
              {cancelLabel}
            </button>
          )}
          {confirmLabel && (
            <button
              type="button"
              onClick={onConfirm}
              className="font-sans text-[16px] font-bold leading-[1.25] bg-nvidia-green text-nvidia-ink px-[24px] py-[11px] h-[44px] rounded-sm active:bg-nvidia-green-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green transition-colors duration-100"
            >
              {confirmLabel}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
