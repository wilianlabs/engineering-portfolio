export function distance(a,b){const rad=n=>n*Math.PI/180,R=6371000,lat=rad(b.lat-a.lat),lon=rad(b.lon-a.lon),h=Math.sin(lat/2)**2+Math.cos(rad(a.lat))*Math.cos(rad(b.lat))*Math.sin(lon/2)**2;return 2*R*Math.asin(Math.sqrt(Math.min(1,h)));}
export function start(mode,now=Date.now()){if(!['demo','gps'].includes(mode))throw Error('Modo inválido.');return{id:crypto.randomUUID(),mode,status:'recording',created:now,activeSince:now,elapsed:0,meters:0,points:[],segment:0};}
export function duration(track,now=Date.now()){return track.elapsed+(track.status==='recording'?Math.max(0,now-track.activeSince):0);}
export function addPoint(track,point){
 if(track.status!=='recording')return track;
 if(![point.lat,point.lon,point.time,point.accuracy].every(Number.isFinite)||Math.abs(point.lat)>90||Math.abs(point.lon)>180||point.accuracy<0)throw Error('Coordenada inválida.');
 if(point.accuracy>50)throw Error('Sinal impreciso: aguardando precisão de até 50 m.');
 const last=track.points.at(-1);if(last&&point.time<=last.time)throw Error('Amostra fora de ordem.');
 let extra=0;
 if(last&&last.segment===track.segment){extra=distance(last,point);if(extra/((point.time-last.time)/1000)>10)throw Error('Salto de localização descartado.');}
 if(track.points.length>=5000)throw Error('Limite de 5000 pontos atingido; encerre o percurso.');
 return{...track,meters:track.meters+extra,points:[...track.points,{...point,segment:track.segment}]};
}
export function pause(track,now=Date.now()){if(track.status!=='recording')return track;return{...track,status:'paused',elapsed:duration(track,now),activeSince:null};}
export function resume(track,now=Date.now()){if(track.status!=='paused')return track;return{...track,status:'recording',activeSince:now,segment:track.segment+1};}
export function finish(track,now=Date.now()){if(track.status==='finished')return track;return{...track,status:'finished',elapsed:duration(track,now),activeSince:null};}
export function locationError(code){return({1:'Permissão de localização recusada. Você pode usar o percurso fictício.',2:'Localização indisponível. Confira o sinal e tente novamente.',3:'A localização demorou demais. Tente novamente em local aberto.'})[code]||'Não foi possível obter a localização.';}
export function decodeHistory(raw){if(!raw)return[];const data=JSON.parse(raw);if(!Array.isArray(data)||data.length>50||data.some(t=>!t.id||!['demo','gps'].includes(t.mode)||t.status!=='finished'||!Number.isFinite(t.elapsed)||!Number.isFinite(t.meters)||!Array.isArray(t.points)||t.points.length>5000||t.points.some(p=>![p.lat,p.lon,p.time,p.accuracy,p.segment].every(Number.isFinite))))throw Error('Histórico local inválido; preserve o armazenamento antes de investigar.');return data;}
export const demoPoints=Array.from({length:12},(_,i)=>({lat:-25.40+i*.00007,lon:-49.20+Math.sin(i/3)*.00018,accuracy:5}));
