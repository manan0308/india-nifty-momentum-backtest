import {compare, changes} from './model.js'

const stats = SNAPSHOTS
const $ = id => document.getElementById(id)
const from = $('from'), to = $('to')
const fmt = new Intl.DateTimeFormat('en-GB',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'})
const label = day => fmt.format(new Date(day + 'T00:00:00Z'))
const iso = d => d.toISOString().slice(0,10)
const percent = x => (100*x.both/x.earlier).toFixed(1)+'%'
const node = (tag, text) => {
  const el = document.createElement(tag)
  if (text !== undefined) el.textContent = text
  return el
}
const tr = (cells, tag='td') => {
  const row = node('tr')
  for (const val of cells) row.append(node(tag, val ?? '—'))
  return row
}
const stateHistory = stats.days.map((date,i) => {
  const result = compare(stats, stats.days[i-1] || date, date)
  return [date, result.later, i ? result.added : '', i ? result.dropped : '']
})
for (const input of [from,to]) {
  input.min = stats.start
  input.max = stats.end
  input.onchange = () => {
    if (input===to && to.validity.valid && from.value>to.value) from.value=stats.start
    refresh()
  }
  input.oninput = refresh
}
let rows = null, records = [], mode='later', page=0, worker, bars=[]
const chunk = 50
const modes = {later:'As of', earlier:'Earlier', added:'Added', dropped:'Dropped', both:'In both', union:'All symbols'}

function refresh() {
  const a = from.value, b = to.value
  const invalid = !from.validity.valid || !to.validity.valid || a > b
  $('summary').hidden = $('results').hidden = invalid
  $('invalid').hidden = !invalid
  if (invalid) {
    $('invalid').textContent = a && b && a>b ? 'Choose an earlier date on or before the as-of date.' : 'Select dates from 30 April 2013 through 31 December 2026.'
    return
  }
  const c = compare(stats,a,b)
  $('percent').textContent = percent(c)
  $('sentence').textContent = c.both+' of the '+c.earlier+' symbols on '+label(a)+' also appear in the '+c.later+'-symbol list for '+label(b)+'.'
  const parts = ['dropped','both','added']
  parts.forEach((part,i) => {
    $(part).textContent = c[part]
    document.querySelectorAll('.bar i')[i].style.flex = String(c[part])
  })
  $('bias').textContent = c.added || c.dropped ?
    'Using the later list for a screen on '+label(a)+' would omit '+c.dropped+(c.dropped===1?' symbol':' symbols')+' and incorrectly include '+c.added+'.' :
    'These two dates have the same symbols. Changes between the dates may still have occurred.'
  bars = []
  for (let year=2013; year<=Number(b.slice(0,4)); year++) {
    for (let month=1; month<=12; month++) {
      const day = iso(new Date(Date.UTC(year,month,0)))
      if (day>=stats.start && day<b) bars.push(day)
    }
  }
  bars.push(b)
  const describe = d => {
    const m = compare(stats,d,b)
    return label(d)+' · '+m.both+' of '+m.earlier+' symbols in common ('+percent(m)+')'
  }
  const index = bars.findLastIndex(day => day<=a)
  const range = $('month')
  range.max = String(bars.length-1)
  range.value = index
  range.disabled = bars.length===1
  range.setAttribute('aria-valuetext', describe(a))
  $('chart').replaceChildren(...bars.map((d,i) => {
    const bar = node('i')
    bar.style.height = percent(compare(stats,d,b))
    if (index===i) bar.className = 'active'
    return bar
  }))
  $('readout').textContent = describe(a)
  $('back').disabled = a===stats.start
  $('forward').disabled = a===b
  $('last').textContent = label(b)
  if (!rows) return
  records = changes(rows,a,b)
  c.union = c.earlier + c.added
  $('filters').replaceChildren(...Object.entries(modes).map(([key,text]) => {
    const btn = node('button',text+' '+c[key])
    btn.setAttribute('aria-pressed',String(key===mode))
    btn.onclick = () => {
      mode=key
      page=0
      for (const option of $('filters').children) option.setAttribute('aria-pressed',String(option===btn))
      show()
    }
    return btn
  }))
  page=0
  show()
}

function selected() {
  const query = $('query').value.toUpperCase().trim()
  return records.filter(r => {
    const include = mode==='union' || (mode==='earlier' ? r.first : mode==='later' ? r.last :
      mode==='both' ? r.status==='Both' : r.status.toLowerCase()===mode)
    const ids = [r.symbol]
    if (mode!=='later') ids.push(isin(r.first))
    if (mode!=='earlier') ids.push(isin(r.last))
    return include && ids.some(x=>x.includes(query))
  })
}
function isin(row) { return row?.isin && row.isin!=='nan' ? row.isin : '' }
function tableData(filtered, csv) {
  const fields = ['Symbol','ISIN']
  const single = mode==='later' || mode==='earlier'
  const date = mode==='earlier' ? from.value : to.value
  if (single) fields.push('As of','Entry date')
  else fields.push('Status','Earlier entry','Later entry','Earlier ISIN','Earlier date','Later date')
  const values = filtered.map(r => {
    const item = mode==='earlier' ? r.first : r.last || r.first
    const base = [r.symbol,isin(item)]
    if (single) return [...base,date,item.entry_date]
    return [...base,r.status,r.first?.entry_date,r.last?.entry_date,isin(r.first),from.value,to.value]
  })
  return [fields,...values].map(row => csv ? row : row.slice(0,single ? 4 : 5))
}
function show() {
  const filtered = selected(), count=filtered.length, pages=Math.ceil(count/chunk)
  const [fields,...items] = tableData(filtered.slice(page*chunk,(page+1)*chunk),false)
  $('showing').textContent = count ? count+(count===1?' matching symbol · ':' matching symbols · ')+(mode==='earlier'?label(from.value):mode==='later'?label(to.value):label(from.value)+' → '+label(to.value)) : 'No matches. Try another filter or search.'
  $('head').replaceChildren(tr(fields,'th'))
  $('body').replaceChildren(...items.map(r=>{
    const row=tr(r.map(x=>x || '—'))
    Array.from(row.cells).forEach((cell,i)=>{cell.dataset.label=fields[i]})
    return row
  }))
  $('body').closest('.table').scrollTop=0
  $('page').textContent = count ? 'Page '+(page+1)+' of '+pages : 'No rows'
  $('prev').disabled = !page
  $('next').disabled = page+1>=pages
  $('export').disabled = !count
}
function download(name, data) {
  const csv = data.map(r=>r.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n'
  const link = node('a')
  link.href = URL.createObjectURL(new Blob([csv], {type:'text/csv;charset=utf-8'}))
  link.download = 'nifty500-'+name+'.csv'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
$('history').onclick = () => download('history', [['Effective date','Members','Added','Dropped'],...stateHistory])
$('export').onclick = () => {
  const date = mode==='earlier' ? from.value : mode==='later' ? to.value : from.value+'-'+to.value
  download(mode+'-'+date,tableData(selected(),true))
}
$('events').replaceChildren(...[...stateHistory].reverse().map(([d,n,add,drop])=>{
  const row = tr(['',n,add===''?'—':add,drop===''?'—':drop])
  const btn = node('button',label(d))
  btn.onclick = () => {
    to.value = d
    from.value = d===stats.start ? d : iso(new Date(Date.parse(d)-86400000))
    refresh()
    const picker = document.querySelector('.picker')
    picker.focus({preventScroll:true})
    picker.scrollIntoView({block:'start'})
  }
  row.firstChild.append(btn)
  return row
}))
function setEarlier(day) {
  if (!day) return
  from.value=day
  refresh()
}
$('month').oninput = () => setEarlier(bars[Number($('month').value)])
$('back').onclick = () => setEarlier(bars.findLast(day => day<from.value))
$('forward').onclick = () => setEarlier(bars.find(day => day>from.value))
$('query').oninput = () => {page=0;show()}
$('query').onkeydown = e => {
  if (e.key==='Enter') e.currentTarget.blur()
}
$('prev').onclick = () => {page--;show()}
$('next').onclick = () => {page++;show()}
$('all').onclick = () => {from.value=stats.start;to.value=stats.end;refresh()}
document.querySelectorAll('[data-years]').forEach(btn => btn.onclick=()=>{
  if (!to.validity.valid) to.value=stats.end
  const d = new Date(to.value)
  const month = d.getUTCMonth()
  d.setUTCFullYear(d.getUTCFullYear()-Number(btn.dataset.years))
  if (d.getUTCMonth()!==month) d.setUTCDate(0)
  from.value = iso(d)<stats.start ? stats.start : iso(d)
  refresh()
})
function stop(message='',error=false) {
  worker?.terminate()
  worker=null
  $('cancel').hidden=true
  $('choose').disabled=false
  $('message').textContent=message
  $('message').className=error?'error':''
}
$('cancel').onclick=()=>stop('Reading cancelled.')
$('choose').onclick=()=>$('file').click()
$('file').onchange=()=>{
  const file = $('file').files[0]
  if (!file) return
  $('file').value=''
  $('choose').disabled=true
  $('cancel').hidden=false
  $('message').className=''
  $('message').textContent='Checking the local file…'
  try { worker = new Worker('./reader.js') }
  catch { return stop('Could not start the local file reader. Use HTTPS or localhost.',true) }
  worker.onerror=()=>stop('Could not start the local file reader. Use HTTPS or localhost.',true)
  worker.onmessage=({data})=>{
    if (data.error) return stop(data.error,true)
    if ('progress' in data) {
      $('message').textContent='Reading locally · '+data.progress+'% of the archive scanned'
      return
    }
    stop()
    rows=data.rows
    $('import').hidden=true
    $('list').hidden=$('clear').hidden=false
    refresh()
  }
  worker.postMessage(file)
}
$('clear').onclick=()=>{
  rows=null
  records=[]
  mode='later'
  $('query').value=''
  $('body').replaceChildren()
  $('list').hidden=$('clear').hidden=true
  $('import').hidden=false
  $('choose').focus({preventScroll:true})
}
refresh()
