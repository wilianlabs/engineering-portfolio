export const brand='Tempo em contexto',eyebrow='PREVISÃO · API PÚBLICA',title='Uma semana, em perspectiva.';
export const description='Compare temperaturas e precipitação previstas. Escolha uma cidade e um indicador; a tabela mantém os valores e suas unidades acessíveis.';
export const source='Open-Meteo Forecast API',docs='https://open-meteo.com/en/docs',license='https://open-meteo.com/en/license';
export const limitation='Previsões podem mudar. Uso demonstrativo não comercial. Dados Open-Meteo sob CC BY 4.0, reorganizados para visualização; sem garantia para decisões de segurança.';
export const queries=[{id:'curitiba',label:'Curitiba',lat:-25.43,lon:-49.27},{id:'florianopolis',label:'Florianópolis',lat:-27.60,lon:-48.55},{id:'sao-paulo',label:'São Paulo',lat:-23.55,lon:-46.63}];
export const metrics=[{key:'maximum',label:'Temperatura máxima',unit:'°C'},{key:'minimum',label:'Temperatura mínima',unit:'°C'},{key:'rain',label:'Precipitação prevista',unit:'mm'}];
export function url(id){const city=queries.find(c=>c.id===id);if(!city)throw Error('Cidade desconhecida.');return `https://api.open-meteo.com/v1/forecast?latitude=${city.lat}&longitude=${city.lon}&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&timezone=America%2FSao_Paulo&forecast_days=7`;}
export function normalize(raw,id){
  const daily=raw.daily,units=raw.daily_units;
  if(!daily||!Array.isArray(daily.time)||!['temperature_2m_max','temperature_2m_min','precipitation_sum'].every(k=>Array.isArray(daily[k])&&daily[k].length===daily.time.length))throw Error('Resposta meteorológica fora do formato esperado.');
  if(units?.temperature_2m_max!=='°C'||units?.temperature_2m_min!=='°C'||units?.precipitation_sum!=='mm')throw Error('Unidades inesperadas na fonte.');
  const value=v=>typeof v==='number'&&Number.isFinite(v)?v:null;
  const rows=daily.time.map((day,i)=>{if(!/^\d{4}-\d{2}-\d{2}$/.test(day))throw Error('Data inválida na fonte.');return{id:day,label:day.split('-').reverse().join('/'),values:{maximum:value(daily.temperature_2m_max[i]),minimum:value(daily.temperature_2m_min[i]),rain:value(daily.precipitation_sum[i])}};});
  return {rows,period:daily.time.length?daily.time[0]+' a '+daily.time.at(-1):'Sem período',note:`Cidade: ${queries.find(c=>c.id===id)?.label}. Horários de America/Sao_Paulo. Previsão, não observação histórica.`};
}
