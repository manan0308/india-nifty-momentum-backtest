import test from 'node:test'
import assert from 'node:assert/strict'
import {summarize,compare,changes,members,extend} from './model.js'

const start='2025-01-01',end='2025-12-31'
const rows=[
  {symbol:'A',entry_date:start,exit_date:'2025-04-01'},
  {symbol:'A',entry_date:'2025-08-01',exit_date:null},
  {symbol:'B',entry_date:'2025-04-01',exit_date:null},
  {symbol:'C',entry_date:start,exit_date:null}
]
const data = summarize(rows,start,end)
test('boundary activation and same-day comparisons',()=>{
  assert.deepEqual([...members(rows,'2025-04-01').keys()],['B','C'])
  assert.deepEqual(compare(data,'2025-04-01','2025-04-01'),{earlier:2,later:2,both:2,dropped:0,added:0})
})
test('endpoint classification handles exits, additions and re-entry',()=>{
  assert.deepEqual(changes(rows,start,'2025-07-31').map(r=>r.status),['Dropped','Added','Both'])
  assert.deepEqual(changes(rows,start,end).map(r=>r.status),['Both','Added','Both'])
})
test('the public summary excludes raw records and agrees with symbol comparisons',()=>{
  assert.deepEqual(Object.keys(data),['days','overlap','start','end'])
  for (const a of data.days) for (const b of [...data.days,end].filter(d=>d>=a)) {
    const counts = compare(data,a,b), results = changes(rows,a,b)
    for (const key of ['both','added','dropped']) {
      assert.equal(counts[key],results.filter(r=>r.status.toLowerCase()===key).length)
    }
  }
})
test('no extrapolation and no reversed range',()=>{
  assert.throws(()=>compare(data,'2024-12-31',end),RangeError)
  assert.throws(()=>compare(data,start,'2026-01-01'),RangeError)
  assert.throws(()=>compare(data,end,start),RangeError)
})

test('effective-date ledger closes a specific ISIN and leaves the source unchanged', () => {
  const original = [{symbol:'A', isin:'X', entry_date:start, exit_date:null}]
  const ledger = {end, rows:2, events:[{effective:'2025-09-30', reason:'review',
    remove:{A:'X'}, add:{B:'Y'}, count:1}]}
  const result = extend(original,ledger)
  assert.deepEqual([...members(result,'2025-09-29').keys()], ['A'])
  assert.deepEqual([...members(result,'2025-09-30').keys()], ['B'])
  assert.equal(original[0].exit_date,null)
  assert.throws(()=>extend(result,ledger))
  assert.throws(()=>extend([{...original[0],isin:'Z'}],ledger))
})
