import {build} from 'esbuild'
import {createHash} from 'node:crypto'
import {readFile, writeFile, mkdir, copyFile} from 'node:fs/promises'
import {parseArgs} from 'node:util'
import {parquetReadObjects} from 'hyparquet'
import {decompress} from 'fzstd'
import {summarize, extend} from './model.js'

const {values:{input, output}} = parseArgs({options:{
  input:{type:'string',default:'../data/db/nifty500_membership.parquet'},
  output:{type:'string',default:'dist'}
}})
const manifest = JSON.parse(await readFile('../dataset/manifest.json'))
const file = manifest.files.find(item => item.path === 'nifty500_membership.parquet')
const ledger = JSON.parse(await readFile('../dataset/nifty500_2026.json'))
const buffer = await readFile(input)
const digest = createHash('sha256').update(buffer).digest('hex')
if (ledger.base_sha256 !== file.sha256) throw Error('Membership base has changed.')
if (digest !== file.sha256 && digest !== ledger.parquet.sha256)
  throw Error('Use the membership Parquet from the pinned dataset release.')
const raw = await parquetReadObjects({file: Uint8Array.from(buffer).buffer, compressors:{ZSTD:bytes=>decompress(bytes)}})
const rows = digest === file.sha256 ? extend(raw, ledger) : raw
const ordered = rows.map(r => [r.symbol,r.isin,r.entry_date,r.exit_date,r.exit_reason])
  .sort(([a,,b],[c,,d]) => a===c ? (b<d?-1:1) : (a<c?-1:1))
const plain = ordered.map(row => row.join(',')+'\n').join('')
if (createHash('sha256').update(plain).digest('hex') !== ledger.intervals_sha256)
  throw Error('Reviewed interval checksum failed.')
const stats = summarize(rows, '2013-04-30', ledger.end)
await mkdir(output, {recursive:true})
const options = {bundle:true, target:'es2023', minify:true, legalComments:'none'}
await build({...options,entryPoints:['app.js'],outfile:output+'/app.js',define:{SNAPSHOTS:JSON.stringify(stats)}})
await build({...options,entryPoints:['reader.js'],outfile:output+'/reader.js',define:{MEMBER:JSON.stringify(file),LEDGER:JSON.stringify(ledger)}})
for (const f of ['index.html', 'style.css']) await copyFile(f, output+'/'+f)
const notices = await Promise.all(['fzstd','hyparquet'].map(async name =>
  name+'\n'+await readFile('node_modules/'+name+'/LICENSE','utf8')))
await writeFile(output+'/licenses.txt',notices.join('\n\n'))
console.log('Built',stats.days.length,'historical states in',output,'using the reviewed event ledger.')
