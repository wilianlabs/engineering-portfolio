// Explicitly invoked refresh of documented, public, non-personal demonstration snapshots.
import {writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const config=await import(pathToFileURL(resolve('public/config.js'))),payloads={};
for(const query of config.queries){
  const response=await fetch(config.url(query.id),{signal:AbortSignal.timeout(20000)});
  if(!response.ok)throw Error(`Fonte respondeu HTTP ${response.status}`);
  const raw=await response.json();const parsed=config.normalize(raw,query.id);
  payloads[query.id]=raw;console.log(query.label+': '+parsed.rows.length+' registros');
}
await writeFile(resolve('public/sample.json'),JSON.stringify({source:config.source,docs:config.docs,license:config.license,capturedAt:new Date().toISOString(),payloads},null,2)+'\n');
