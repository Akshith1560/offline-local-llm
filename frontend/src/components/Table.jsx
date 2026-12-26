// NVIDIA table: canvas cells, 1px hairline rules, no shadow, ink header, muted body.
// Alternating rows use surface-soft per the surface palette.
export default function Table({ columns, rows, className = '' }) {
  return (
    <div className={`overflow-x-auto border border-nvidia-hairline rounded-sm ${className}`}>
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="bg-nvidia-canvas text-nvidia-ink">
            {columns.map((col) => (
              <th
                key={col}
                className="px-[16px] py-[12px] border-b border-nvidia-hairline text-[15px] font-bold leading-[1.5]"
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
  )
}
