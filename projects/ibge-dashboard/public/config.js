export const brand='Municípios em contexto',eyebrow='IBGE · CENSO DEMOGRÁFICO',title='Lugares diferentes. Dados comparáveis.';
export const description='Curitiba, Londrina e Maringá: população, área e densidade no Censo 2022. Selecione um município em Destaque e compare os três no gráfico e na tabela.';
export const source='IBGE, SIDRA tabela 4714, Censo 2022',docs='https://servicodados.ibge.gov.br/api/docs/agregados?versao=3',license='https://www.ibge.gov.br/acesso-informacao/dados-abertos.html';
export const limitation='Dados de referência 2022; a data da consulta não transforma o Censo em estimativa atual. Comparação descritiva de três municípios do Paraná, sem inferência causal. Fonte e unidades preservadas.';
export const queries=[{id:'parana',label:'Curitiba, Londrina e Maringá (PR)'}];
export const metrics=[{key:'93',label:'População residente',unit:'pessoas'},{key:'6318',label:'Área territorial',unit:'km²'},{key:'614',label:'Densidade demográfica',unit:'hab/km²'}];
export function url(){return 'https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93%7C6318%7C614?localidades=N6%5B4106902,4113700,4115200%5D';}
export function normalize(raw){
  if(!Array.isArray(raw))throw Error('Resposta IBGE fora do formato esperado.');
  const expected={'93':'Pessoas','6318':'Quilômetros quadrados','614':'Habitante por quilômetro quadrado'},map=new Map();
  for(const item of raw){if(!Object.hasOwn(expected,item.id))continue;if(item.unidade!==expected[item.id])throw Error('Unidade inesperada no IBGE.');
    if(!Array.isArray(item.resultados))throw Error('Séries ausentes no IBGE.');
    for(const result of item.resultados){if(!Array.isArray(result.series))throw Error('Séries inválidas no IBGE.');for(const series of result.series){const local=series.localidade;if(!local?.id||!local.nome)throw Error('Município inválido na fonte.');if(!map.has(local.id))map.set(local.id,{id:local.id,label:local.nome,values:{'93':null,'6318':null,'614':null}});const text=series.serie?.['2022'];map.get(local.id).values[item.id]=typeof text==='string'&&/^\d+(?:\.\d+)?$/.test(text)?Number(text):null;}}
  }
  return{rows:[...map.values()].sort((a,b)=>(a.id==='4106902'?-1:b.id==='4106902'?1:a.label.localeCompare(b.label))),period:'Censo 2022',note:'Valores suprimidos/ausentes aparecem como não disponíveis, nunca como zero.'};
}
