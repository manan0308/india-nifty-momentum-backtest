import {extend} from './model.js'
import {parquetReadObjects} from 'hyparquet'
import {Decompress, decompress} from 'fzstd'

// Stream tar members past a 512-byte header buffer. Keep only a candidate
// of the exact membership file size. PAX archives can truncate member names.
async function extract(file) {
  const header = new Uint8Array(512), decoder = new TextDecoder()
  let filled = 0, skip = 0, candidate, found, written = 0, expanded = 0
  const stream = new Decompress(chunk => {
    expanded += chunk.length
    if (expanded > 2_000_000_000) throw Error('Unexpected archive size.')
    for (let i = 0; i < chunk.length && !found;) {
      if (skip) {
        const n = Math.min(chunk.length-i,skip)
        if (candidate) {
          const count = Math.min(n, candidate.length-written)
          candidate.set(chunk.subarray(i, i+count), written)
          written += count
          if (written === candidate.length && decoder.decode(candidate.subarray(0,4)) === 'PAR1')
            found = candidate
        }
        skip -= n
        i += n
      } else {
        const n = Math.min(chunk.length-i,512-filled)
        header.set(chunk.subarray(i,i+n),filled)
        filled += n
        i += n
        if (filled === 512) {
          const size = parseInt(decoder.decode(header.subarray(124,136)),8) || 0
          candidate = size === MEMBER.size_bytes ? new Uint8Array(size) : null
          skip = Math.ceil(size/512)*512
          filled = written = 0
        }
      }
    }
  })
  const step = 1024*1024
  for (let i=0; i<file.size && !found; i+=step) {
    const chunk = new Uint8Array(await file.slice(i,i+step).arrayBuffer())
    stream.push(chunk, i+step >= file.size)
    if (i % (step*8) === 0) postMessage({progress:Math.floor(100*i/file.size)})
  }
  if (!found) throw Error('Membership file not found in archive.')
  return found.buffer
}

self.onmessage = async ({data:file}) => {
  try {
    if (file.size > 650000000 || (file.size !== MEMBER.size_bytes && file.size !== LEDGER.parquet.size_bytes && !file.name.toLowerCase().endsWith('.tar.zst')))
      throw Error('Choose a verified membership Parquet or the August 2026 .tar.zst archive.')
    const buffer = [MEMBER.size_bytes,LEDGER.parquet.size_bytes].includes(file.size) ? await file.arrayBuffer() : await extract(file)
    const hash = await crypto.subtle.digest('SHA-256', buffer)
    const hex = [...new Uint8Array(hash)].map(x => x.toString(16).padStart(2,'0')).join('')
    if (hex !== MEMBER.sha256 && hex !== LEDGER.parquet.sha256) throw Error('Unrecognised membership file.')
    const raw = await parquetReadObjects({file:buffer, compressors:{ZSTD:bytes=>decompress(bytes)}})
    const rows = hex === MEMBER.sha256 ? extend(raw, LEDGER) : raw
    if (rows.length !== LEDGER.rows) throw Error('Unexpected number of membership records.')
    postMessage({rows})
  } catch (err) {
    postMessage({error:err.message + ' Try the extracted nifty500_membership.parquet file.'})
  }
}
