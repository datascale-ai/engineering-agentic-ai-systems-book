import fs from 'node:fs/promises';
import path from 'node:path';
import {performance} from 'node:perf_hooks';
import {fileURLToPath,pathToFileURL} from 'node:url';

// The API key is passed in memory or read from an environment variable, never saved.
export async function runStudy({key,root,limit=300,onProgress=()=>{}}){
  if(!key) throw new Error('Missing API credential');
  const plan=JSON.parse(await fs.readFile(path.join(root,'plan.json'),'utf8'));
  const requests=JSON.parse(await fs.readFile(path.join(root,'requests.json'),'utf8'));
  const outfile=path.join(root,'responses.jsonl');
  let completed=new Set();
  try{for(const line of (await fs.readFile(outfile,'utf8')).trim().split('\n')){if(line)completed.add(JSON.parse(line).key);}}catch(e){if(e.code!=='ENOENT')throw e;}
  const pending=requests.filter(r=>!completed.has(r.key)).slice(0,Math.min(limit,plan.max_requests));
  let next=0,done=0,halt=false;
  const started=new Date().toISOString();
  async function worker(){
    while(!halt&&next<pending.length){
      const request=pending[next++];
      const begin=performance.now();
      let record={key:request.key,strategy:request.strategy,task_id:request.task.id,chapter:request.task.chapter,
                  sample:request.sample??null,started_at:new Date().toISOString()};
      try{
        const response=await fetch('https://api.deepseek.com/chat/completions',{
          method:'POST',redirect:'error',headers:{'Content-Type':'application/json','Authorization':'Bearer '+key},
          body:JSON.stringify({model:plan.model,messages:request.messages,thinking:plan.thinking,
                               temperature:plan.temperature,max_tokens:request.max_tokens,stream:false}),
          signal:AbortSignal.timeout(plan.timeout_seconds*1000)});
        const data=await response.json().catch(()=>({}));
        record={...record,http_status:response.status,response_id:data.id??null,model:data.model??null,
                content:data.choices?.[0]?.message?.content??null,finish_reason:data.choices?.[0]?.finish_reason??null,
                usage:data.usage??null,error_code:data.error?.code??null};
        if([401,402,403].includes(response.status))halt=true;
      }catch(e){record={...record,http_status:null,error_code:e.name};}
      record.elapsed_ms=performance.now()-begin;
      await fs.appendFile(outfile,JSON.stringify(record)+'\n','utf8');
      done++;
      if(done%10===0||done===pending.length||halt)onProgress({done,total:pending.length,halt});
    }
  }
  await Promise.all(Array.from({length:plan.concurrency},worker));
  return {started,finished:new Date().toISOString(),completed_this_run:done,previously_completed:completed.size,halt};
}

if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  const root=process.argv[2]||path.join(path.dirname(fileURLToPath(import.meta.url)),'studies/deepseek_2026-12-02');
  const result=await runStudy({key:process.env.DEEPSEEK_API_KEY,root,onProgress:p=>console.log(JSON.stringify(p))});
  console.log(JSON.stringify(result));
}
