export default function ChartCard({
  title,
  subtitle,
  data = [],
  series = [],
  type = 'line',
  height = 220,
  rightSlot,
}) {
  const width = 620;
  const padL = 42;
  const padR = 28;
  const padT = 16;
  const padB = 28;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;

  const allValues = data.flatMap((d) => series.map((s) => Number(d[s.key] ?? 0)));
  const maxVal = Math.max(10, ...(allValues.length ? allValues : [100]));
  const minVal = 0;

  const xPos = (idx) => {
    if (data.length <= 1) return padL + innerW / 2;
    return padL + (idx / (data.length - 1)) * innerW;
  };

  const yPos = (val) => {
    const ratio = (val - minVal) / (maxVal - minVal || 1);
    return padT + innerH - ratio * innerH;
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
        <div>
          <h3 className="font-display font-bold text-sm sm:text-base text-slate-900">{title}</h3>
          {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {series.map((s) => (
            <div key={s.key} className="flex items-center gap-1.5 text-xs text-slate-600">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: s.color }}
              />
              <span>{s.label}</span>
            </div>
          ))}
          {rightSlot}
        </div>
      </div>

      {data.length === 0 ? (
        <div className="h-44 flex items-center justify-center text-xs text-slate-400">
          No telemetry points available yet.
        </div>
      ) : (
        <div className="w-full overflow-x-auto">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="w-full min-w-[440px] h-auto"
            role="img"
            aria-label={title}
          >
            {[0, 0.25, 0.5, 0.75, 1].map((tick) => {
              const val = Math.round(minVal + tick * (maxVal - minVal));
              const y = yPos(val);
              return (
                <g key={tick}>
                  <line
                    x1={padL}
                    y1={y}
                    x2={width - padR}
                    y2={y}
                    stroke="#e2e8f0"
                    strokeDasharray="3 3"
                  />
                  <text
                    x={padL - 8}
                    y={y + 4}
                    textAnchor="end"
                    fontSize="10"
                    fill="#64748b"
                  >
                    {val}
                  </text>
                </g>
              );
            })}

            {type === 'bar'
              ? data.map((d, idx) => {
                  const groupW = innerW / Math.max(data.length, 1);
                  const barW = Math.min(24, (groupW * 0.7) / Math.max(series.length, 1));
                  const startX = padL + idx * groupW + (groupW - barW * series.length) / 2;
                  return (
                    <g key={d.label || idx}>
                      {series.map((s, sIdx) => {
                        const val = Number(d[s.key] ?? 0);
                        const y = yPos(val);
                        const h = Math.max(2, padT + innerH - y);
                        return (
                          <rect
                            key={s.key}
                            x={startX + sIdx * barW}
                            y={y}
                            width={Math.max(4, barW - 2)}
                            height={h}
                            rx={4}
                            fill={s.color}
                          />
                        );
                      })}
                      <text
                        x={padL + idx * groupW + groupW / 2}
                        y={height - 8}
                        textAnchor="middle"
                        fontSize="10"
                        fill="#64748b"
                      >
                        {d.label}
                      </text>
                    </g>
                  );
                })
              : series.map((s) => {
                  const points = data
                    .map((d, i) => `${xPos(i)},${yPos(Number(d[s.key] ?? 0))}`)
                    .join(' ');
                  return (
                    <g key={s.key}>
                      <polyline
                        fill="none"
                        stroke={s.color}
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        points={points}
                      />
                      {data.map((d, i) => (
                        <circle
                          key={`${s.key}-${i}`}
                          cx={xPos(i)}
                          cy={yPos(Number(d[s.key] ?? 0))}
                          r="3.2"
                          fill="#ffffff"
                          stroke={s.color}
                          strokeWidth="2"
                        />
                      ))}
                    </g>
                  );
                })}

            {type === 'line' &&
              data.map((d, idx) => {
                if (data.length > 8 && idx % Math.ceil(data.length / 6) !== 0 && idx !== data.length - 1) {
                  return null;
                }
                return (
                  <text
                    key={`lbl-${idx}`}
                    x={xPos(idx)}
                    y={height - 8}
                    textAnchor="middle"
                    fontSize="10"
                    fill="#64748b"
                  >
                    {d.label}
                  </text>
                );
              })}
          </svg>
        </div>
      )}
    </div>
  );
}
