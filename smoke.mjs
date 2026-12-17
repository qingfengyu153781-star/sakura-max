// Offline contract test: no Python, Max, or filesystem writes.
import assert from 'node:assert/strict'
import cp from 'node:child_process'
import {syncBuiltinESMExports} from 'node:module'
import {fileURLToPath} from 'node:url'
import path from 'node:path'
import {realpath} from 'node:fs/promises'
const cwd = await realpath(fileURLToPath(new URL('.',import.meta.url)))
const exec = {agent:{session:{header:{cwd}}}}
const project = 'examples/detail.json'
const output = 'offline_'+process.pid
const original = cp.execFile
const old = process.env.SAKURA_MAX_PYTHON
let calls = 0, response = '{"ok":true}\n', failure = null
try {
  process.env.SAKURA_MAX_PYTHON = 'fake python.exe'
  cp.execFile = (bin,argv,opts,cb)=>{
    calls++
    assert.equal(bin,'fake python.exe')
    assert.equal(opts.shell,false)
    assert.equal(opts.timeout,3600000)
    assert.deepEqual(argv,['-B','-E','-s','-X','utf8',path.join(cwd,'engine','run.py'),action,path.join(cwd,output),
      ...(action==='init'?[]:['--project',path.join(cwd,project)])])
    cb(failure,{stdout:response,stderr:''})
  }
  syncBuiltinESMExports()
  const {apply} = await import('./index.js')
  let tool, provider, action
  apply({tools:{register:t=>tool=t},skills:{registerProvider:p=>provider=p()}})
  assert.equal(tool.name,'sakura_max')
  assert.equal(tool.timeoutMs,3600000)
  const skills = await provider.list()
  assert.equal(skills.length,3)
  for(const s of skills) assert.ok((await provider.get(s)).content.length>500)
  const run = async args=>JSON.parse((await tool.execute(args,exec)).result)
  assert.ok((await run({action:'help'})).actions.publish)
  const base = {action:'check',output,project}
  const bad = [{action:'constructor'},{action:'init'},{command:'cmd'},
    ...['..','CON.txt','a.','a/b','a&b','assets','index.js','x:ads'].map(output=>({output})),
    ...[undefined,'../a.json','D:foo.json','a.dwg','a:ads.json',path.resolve(cwd,project)].map(project=>({project}))]
  for(const patch of bad) await assert.rejects(run({...base,...patch}))
  await assert.rejects(tool.execute(base,{}))
  assert.equal(calls,0)
  for(action of ['init','check','build','preview','publish']) assert.deepEqual(await run(action==='init'?{action,output}:{...base,action}),{ok:true})
  assert.equal(calls,5)
  action='check'
  response='{}\n{}'
  await assert.rejects(run(base),/one JSON line/)
  response='[]'
  await assert.rejects(run(base),/JSON object/)
  failure=Object.assign(Error('invalid'),{code:2,stdout:'{"error":"bad input"}'})
  assert.deepEqual(await run(base),{error:'bad input',ok:false,exitCode:2})
  console.log(JSON.stringify({skills:skills.length,invalid:bad.length+1,actions:6,protocol:3,offline:true}))
} finally {
  cp.execFile=original
  syncBuiltinESMExports()
  if(old===undefined) delete process.env.SAKURA_MAX_PYTHON
  else process.env.SAKURA_MAX_PYTHON=old
}
