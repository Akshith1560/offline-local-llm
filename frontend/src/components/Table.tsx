// NVIDIA table: canvas cells, 1px hairline rules, no shadow, ink header, muted body.
// Alternating rows use surface-soft per the surface palette. Optional caption for
// diagnostics / data panels.
type Props = {
  columns: string[]; rows: React.ReactNode[][]; caption?: string; className?: string
}

export default function Table({ columns, rows, caption, className = '' }: Props) {
  return (
    <div className={`overflow-x-auto border border-nvidia-hairline rounded-sm ${className}`}>
      {caption && (
        <caption className="mx-auto mb-[12px] mt-[4px] text-[12px] font-bold leading-[1.25] uppercase text-nvidia-mute">
          {caption}
        </caption>
      )}
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="bg-nvidia-surface-soft text-nvidia-ink">
            {columns.map((col) => (
              <th
                key={col}
                className="px-[16px] py-[12px] border-b border-nvidia-hairline text-[12px] font-bold leading-[1.25] uppercase text-nvidia-mute"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr
              key={i}
              className={`bg-nvidia-canvas ${
                i % 2 === 1 ? 'bg-nvidia-surface-soft' : ''
              } text-nvidia-body border-b border-nvidia-hairline last:border-0`}
            >
              {row.map((cell, j) => (
                <td key={j} className="px-[16px] py-[12px] text-[15px] leading-[1.5]">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
