import {readFile, realpath, stat, lstat} from 'node:fs/promises'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {fileURLToPath} from 'node:url'
import path from 'node:path'

export const name = 'sakura-max'
export const inject = ['tools', 'skills']
const root = fileURLToPath(new URL('.', import.meta.url))
const actions = {
  help:'内置帮助', init:'生成项目样例，不传 project', check:'校验结构与尺寸',
  build:'生成原生 .max 并回读', preview:'另出小样供审图', publish:'高清图与资源包'
}
const standard = '樱霞室内 Max：支持约定的旧 CAD 结构化 JSON，不直接解析任意 DWG。图纸尺寸优先，未知值列为试配。先 check，再核对原生回读与小样，最后 publish；每次换新目录。文件存在不代表视觉认可或施工批准。'
const skills = Object.entries({
  intake:'从图纸收集净尺寸、统一坐标并编制项目 JSON',
  build:'核查洞口、家具、材质和场景回读，生成小样',
  review:'按视角审查小样与高清图，核查资源包并交付'
}).map(([id,description]) => ({
  name:'sakura-max-'+id, description, provider:name, source:'bundled', rank:600,
  invocation:{modelInvocable:true,userInvocable:true}, resourceBase:{kind:'directory',path:root},
  locator:new URL('./skills/'+id+'/SKILL.md',import.meta.url)
}))
const reserved = /^(?:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\s*\.|$)/iu
async function projectPath(dir, value) {
  if (typeof value !== 'string' || !/\.json$/i.test(value) || /[\x00-\x1f<>:"|?*]/.test(value) ||
      value.split(/[\\/]/).some(s => !s || /[. ]$/.test(s) || reserved.test(s)))
    throw Error('project: relative JSON path required')
  const file = await realpath(path.resolve(dir,value))
  const rel = path.relative(dir,file)
  if (!rel || rel === '..' || rel.startsWith('..'+path.sep) || path.isAbsolute(rel) ||
      !/\.json$/i.test(file) || !(await stat(file)).isFile()) throw Error('invalid project or outside workspace')
  return file
}
function parse(stdout) {
  const line = stdout.trim()
  if (/[\r\n]/.test(line)) throw Error('expected one JSON line')
  const data = JSON.parse(line)
  if (!data || typeof data !== 'object' || Array.isArray(data)) throw Error('expected JSON object')
  return data
}
async function execute(args,exec) {
  if (!args || typeof args.action !== 'string' || !Object.hasOwn(actions,args.action) ||
      Object.keys(args).some(k => !['action','project','output'].includes(k))) throw Error('invalid arguments')
  const {action,output,project} = args
  if (action === 'help') return {result:JSON.stringify({standard,actions,skills:skills.map(s=>s.name),
    project:'check/build/preview/publish 必填，会话内相对 JSON 路径',output:'除 help 外必填，未使用的单级目录名',
    env:['SAKURA_MAX_PYTHON','SAKURA_MAX_BATCH']})}
  if (action === 'init' && project !== undefined) throw Error('init takes no project')
  const cwd = exec?.agent?.session?.header?.cwd || exec?.agent?.cwd
  if (!cwd || !path.isAbsolute(cwd)) throw Error('session cwd required')
  const dir = await realpath(cwd)
  if (typeof output !== 'string' || !/^[a-zA-Z0-9_一-龥][a-zA-Z0-9_.一-龥-]{0,63}$/u.test(output) ||
      output.endsWith('.') || reserved.test(output)) throw Error('output: new folder name only')
  const dest = path.join(dir,output)
  const argv = ['-B','-E','-s','-X','utf8',path.join(root,'engine','run.py'),action,dest]
  if (action !== 'init') argv.push('--project',await projectPath(dir,project))
  try { await lstat(dest); throw Error('output already exists') }
  catch (e) { if (e.code !== 'ENOENT') throw e }
  // The engine must also create dest exclusively to handle concurrent callers.
  let stdout
  try {
    ;({stdout} = await promisify(execFile)(process.env.SAKURA_MAX_PYTHON || 'python',argv,{
      cwd:root, shell:false, windowsHide:true, timeout:3600000, signal:exec?.signal,
      encoding:'utf8',maxBuffer:8*1024*1024
    }))
  } catch (e) {
    if (!e.killed && typeof e.code === 'number' && e.stdout?.trim()) {
      const error = parse(e.stdout)
      return {result:JSON.stringify({...error,ok:false,exitCode:e.code})}
    }
    throw Error(String(e.message+' '+(e.stderr || '').slice(-900)))
  }
  return {result:JSON.stringify(parse(stdout))}
}
export function apply(ctx) {
  ctx.skills.registerProvider(()=>({name,list:async()=>skills,get:async c=>{
    const entry = skills.find(v=>v.name===c.name)
    if (!entry) throw Error('unknown skill')
    return {...entry,content:standard+'\n\n'+await readFile(entry.locator,'utf8')}
  }}))
  ctx.tools.register({name:'sakura_max',description:standard+' 先 help 并加载 sakura-max-intake、build、review 技能。init 样例；build 原生场景；preview 小样；publish 高清及资源包。',
    timeoutMs:3600000, isConcurrencySafe:()=>false,execute,
    parameters:{type:'object',required:['action'],additionalProperties:false,properties:{
      action:{type:'string',enum:Object.keys(actions)},project:{type:'string',description:'会话内 JSON 相对路径，init/help 不传'},
      output:{type:'string',description:'未使用的单级目录名，除 help 外必填'}
    }},output:{schema:{type:'object',properties:{result:{type:'string'}},required:['result'],additionalProperties:false},
      render:(_,v)=>[{type:'text',text:v.result}]}
  })
}
