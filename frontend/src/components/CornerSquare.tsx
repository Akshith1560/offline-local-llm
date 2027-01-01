// NVIDIA design-system decorative motif: ~12px solid green square anchored to a card corner.
type Props = {
  className?: string
}

export default function CornerSquare({ className = '' }: Props) {
  return (
    <span
      className={`inline-block w-[12px] h-[12px] bg-nvidia-green rounded-none ${className}`}
      aria-hidden="true"
    />
  )
}
