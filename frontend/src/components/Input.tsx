// NVIDIA text inputs: canvas background, ink text, 1px hairline border, 2px radius,
// green 2px border is the only focus signal. 44px height (text) / 40px (search).
type Props = React.InputHTMLAttributes<HTMLInputElement> & {
  variant?: 'text' | 'search'
}

export default function Input({ variant = 'text', value, onChange, placeholder, className = '', ...rest }: Props) {
  const base =
    'font-sans text-[16px] leading-[1.5] bg-nvidia-canvas text-nvidia-ink border border-nvidia-hairline rounded-sm transition-colors duration-100 focus:border-2 focus:border-nvidia-green focus:outline-none focus-visible:ring-2 focus-visible:ring-nvidia-green disabled:bg-nvidia-surface-soft disabled:text-nvidia-ash disabled:cursor-not-allowed'

  const size =
    variant === 'search'
      ? 'px-[16px] py-[10px] h-[40px]'
      : 'px-[16px] py-[12px] h-[44px]';

  return (
    <input
      className={`${base} ${size} ${className}`}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      disabled={rest.disabled}
      {...rest}
    />
  );
}
