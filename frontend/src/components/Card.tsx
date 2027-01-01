// NVIDIA card vocabulary: canvas surface, 1px hairline border, 2px radius, no shadow,
// signature green corner-square motif. Padding: product/resource 24px, feature 32px.
// Supports optional rowSpan/colSpan for the bento feature grid.
import CornerSquare from './CornerSquare';

type Props = {
  type?: string
  title?: React.ReactNode
  description?: React.ReactNode
  thumbnail?: React.ReactNode
  badge?: React.ReactNode
  action?: React.ReactNode
  className?: string
  children?: React.ReactNode
  rowSpan?: number
  colSpan?: number
}

export default function Card({
  type = 'feature',
  title,
  description,
  thumbnail,
  badge,
  action,
  className = '',
  children,
  rowSpan,
  colSpan,
}: Props) {
  const pad = type === 'feature' ? 'p-xxl' : 'p-xl'; // feature 32px, product/resource 24px
  const span =
    (rowSpan ? `row-span-${rowSpan}` : '') +
    (colSpan ? ` col-span-${colSpan}` : '');

  return (
    <div
      className={`relative bg-nvidia-canvas text-nvidia-ink border border-nvidia-hairline rounded-sm ${pad} ${span} ${className}`}
    >
      <CornerSquare className="absolute left-0 top-0" />
      {badge && (
        <span className="inline-block mb-[12px] px-[10px] py-[4px] bg-nvidia-surface-soft text-nvidia-body text-[14px] font-bold leading-[1.43] uppercase rounded-sm">
          {badge}
        </span>
      )}
      {thumbnail && (
        <div className="mb-[16px] bg-nvidia-surface-soft rounded-sm h-[48px] flex items-center justify-center text-nvidia-mute text-[12px] font-bold">
          {thumbnail}
        </div>
      )}
      {title && (
        <h3 className="text-[17px] font-bold leading-[1.47] mb-[8px]">{title}</h3>
      )}
      {description && (
        <p className="text-[15px] leading-[1.67] mb-[16px]">{description}</p>
      )}
      {children}
      {action && <div className="mt-[8px]">{action}</div>}
    </div>
  );
}
