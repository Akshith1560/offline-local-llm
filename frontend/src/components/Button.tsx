// NVIDIA button vocabulary (button-primary / outline / ghost-link / disabled).
// Height 44px meets WCAG AA touch targets; 2px radius; green is the single accent.
// Transitions are reduced-motion-safe via index.css prefers-reduced-motion override.
type Props = {
  children: React.ReactNode
  variant?: 'primary' | 'primary-on-dark' | 'outline' | 'outline-on-dark' | 'ghost' | 'disabled'
  onClick?: React.MouseEventHandler<HTMLButtonElement>
  disabled?: boolean
  className?: string
}

export default function Button({
  children,
  variant = 'primary',
  onClick,
  disabled,
  className = '',
}: Props) {
  const base =
    'font-sans text-[16px] font-bold leading-[1.25] tracking-normal rounded-sm transition-colors duration-100 disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green focus-visible:ring-offset-2'

  const variants = {
    primary:
      'bg-nvidia-green text-nvidia-ink px-[24px] py-[11px] h-[44px] active:bg-nvidia-green-dark active:text-nvidia-ink',
    'primary-on-dark':
      'bg-nvidia-green text-nvidia-ink px-[24px] py-[11px] h-[44px] active:bg-nvidia-green-dark active:text-nvidia-ink',
    outline:
      'bg-transparent text-nvidia-ink border-2 border-nvidia-green px-[13px] py-[11px] h-[44px] active:bg-nvidia-green active:text-nvidia-ink',
    'outline-on-dark':
      'bg-transparent text-nvidia-on-dark border border-nvidia-on-dark px-[13px] py-[11px] h-[44px] active:bg-nvidia-on-dark active:text-nvidia-ink',
    ghost:
      'bg-transparent text-nvidia-green px-0 py-0 h-auto active:bg-transparent',
    disabled:
      'bg-nvidia-surface-soft text-nvidia-ash px-[24px] py-[11px] h-[44px] cursor-not-allowed',
  }

  return (
    <button
      className={`${base} ${variants[variant]} ${className}`}
      disabled={disabled}
      onClick={disabled ? undefined : onClick}
      type="button"
    >
      {children}
    </button>
  );
}
