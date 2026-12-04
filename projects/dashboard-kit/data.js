export async function readDataset(config,{mode,query,signal,fetcher=fetch,now=()=>new Date().toISOString()}){
  const response=await fetcher(mode==='sample'?'/sample.json':config.url(query),{signal});
  if(!response.ok)throw Error(`Fonte respondeu HTTP ${response.status}.`);
  const body=await response.json();
  if(mode==='sample'){
    if(!body.payloads?.[query]||!Number.isFinite(Date.parse(body.capturedAt)))throw Error('Amostra ausente ou sem data válida.');
    return{result:config.normalize(body.payloads[query],query),received:body.capturedAt};
  }
  return{result:config.normalize(body,query),received:now()};
}
