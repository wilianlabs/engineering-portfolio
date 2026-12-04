export function validNumber(value){return typeof value==='number'&&Number.isFinite(value)?value:null;}
export function chartRows(rows,key,filter=''){
  return rows.filter(r=>r.label.toLocaleLowerCase('pt-BR').includes(filter.toLocaleLowerCase('pt-BR'))).map(r=>({...r,value:validNumber(r.values[key])}));
}
export function drawChart(container,rows,unit){
  const NS='http://www.w3.org/2000/svg',make=(tag,attrs={},text)=>{const el=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))el.setAttribute(k,v);if(text!==undefined)el.textContent=text;return el;};
  container.replaceChildren();const width=800,height=Math.max(60,rows.length*48+20),svg=make('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':`Comparação em ${unit}; valores completos na tabela seguinte.`});
  const values=rows.map(r=>r.value).filter(v=>v!==null),min=Math.min(0,...values),max=Math.max(0,...values),range=max-min||1;
  const x=v=>220+(v-min)/range*420,zero=x(0);svg.append(make('line',{x1:zero,x2:zero,y1:5,y2:height-5}));
  rows.forEach((r,i)=>{const y=i*48+28;svg.append(make('text',{x:4,y},r.label));if(r.value!==null){svg.append(make('rect',{x:Math.min(zero,x(r.value)),y:y-17,width:Math.max(1,Math.abs(x(r.value)-zero)),height:22,rx:3}));svg.append(make('text',{x:655,y},r.value.toLocaleString('pt-BR')+' '+unit));}else svg.append(make('text',{x:230,y},'Não disponível'));});container.append(svg);
}
