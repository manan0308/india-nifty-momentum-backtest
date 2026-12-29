import {build} from 'esbuild'
import {createHash} from 'node:crypto'
import {readFile, writeFile, mkdir, copyFile} from 'node:fs/promises'
import {parseArgs} from 'node:util'
import {parquetReadObjects} from 'hyparquet'
import {decompress} from 'fzstd'
import {summarize} from './model.js'

const {values:{input, output}} = parseArgs({options:{
  input:{type:'string',default:'../data/db/nifty500_membership.parquet'},
  output:{type:'string',default:'dist'}
}})
const manifest = JSON.parse(await readFile('../dataset/manifest.json'))
const file = manifest.files.find(item => item.path === 'nifty500_membership.parquet')
const buffer = await readFile(input)
if (createHash('sha256').update(buffer).digest('hex') !== file.sha256)
  throw Error('Use the membership Parquet from the pinned dataset release.')
const rows = await parquetReadObjects({file: Uint8Array.from(buffer).buffer, compressors:{ZSTD:decompress}})
const stats = summarize(rows, '2013-04-30', '2026-08-07')
await mkdir(output, {recursive:true})
const options = {bundle:true, target:'es2023', minify:true, legalComments:'none'}
await build({...options,entryPoints:['app.js'],outfile:output+'/app.js',define:{SNAPSHOTS:JSON.stringify(stats)}})
await build({...options,entryPoints:['reader.js'],outfile:output+'/reader.js',define:{MEMBER:JSON.stringify(file)}})
for (const f of ['index.html', 'style.css']) await copyFile(f, output+'/'+f)
const notices = await Promise.all(['fzstd','hyparquet'].map(async name =>
  name+'\n'+await readFile('node_modules/'+name+'/LICENSE','utf8')))
await writeFile(output+'/licenses.txt',notices.join('\n\n'))
console.log('Built',stats.days.length,'historical states in',output,'without individual securities.')
