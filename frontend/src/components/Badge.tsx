// NVIDIA badge-tag: document-type / category label, surface-soft fill, uppercase caption-md.
export default function Badge({ children, className = '' }: React.PropsWithChildren<{ className?: string }>) {
  return (
    <span
      className={`inline-block px-[10px] py-[4px] bg-nvidia-surface-soft text-nvidia-body text-[14px] font-bold leading-[1.43] uppercase rounded-sm ${className}`}
      aria-hidden="true"
    >
      {children}
    </span>
  );
}
