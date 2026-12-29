export function members(rows, day) {
  return new Map(rows.filter(r => r.entry_date <= day && (!r.exit_date || day < r.exit_date))
    .map(r => [r.symbol, r]))
}

// Export counts only. Membership is constant between interval boundaries.
export function summarize(rows, start, end) {
  const days = [...new Set([start, ...rows.flatMap(r => [r.entry_date, r.exit_date])])]
    .filter(d => d && d >= start && d <= end).sort()
  const sets = days.map(d => members(rows, d))
  const overlap = sets.map((a,i) => sets.slice(0, i+1).map(b => {
    let n = 0
    for (const symbol of a.keys()) if (b.has(symbol)) n++
    return n
  }))
  return {days, overlap, start, end}
}

export function compare(data, a, b) {
  if (!a || !b || a < data.start || b > data.end || a > b) throw new RangeError('Invalid comparison')
  const i = data.days.findLastIndex(day => day <= a)
  const j = data.days.findLastIndex(day => day <= b)
  const earlier = data.overlap[i][i], later = data.overlap[j][j], both = data.overlap[j][i]
  return {earlier, later, both, added: later-both, dropped: earlier-both}
}

export function changes(rows, a, b) {
  const first = members(rows, a), last = members(rows, b)
  return [...new Set([...first.keys(), ...last.keys()])].sort().map(symbol => ({
    symbol, first: first.get(symbol), last: last.get(symbol),
    status: !first.has(symbol) ? 'Added' : !last.has(symbol) ? 'Dropped' : 'Both'
  }))
}
