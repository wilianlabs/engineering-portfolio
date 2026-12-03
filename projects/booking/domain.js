export const rooms = [
  {id: 1, name: 'Suíte Jardim', capacity: 2, price: 280, area: '24 m²', description: 'Uma pausa a dois, com varanda voltada para o verde e luz suave pela manhã.', amenities: ['Cama queen', 'Varanda', 'Wi-Fi', 'Ar-condicionado'], art: 'jardim'},
  {id: 2, name: 'Chalé Ipê', capacity: 3, price: 360, area: '32 m²', description: 'Mais espaço para desacelerar. Um chalé acolhedor com cantinho de leitura.', amenities: ['Cama queen + solteiro', 'Rede', 'Wi-Fi', 'Ar-condicionado'], art: 'ipe'},
  {id: 3, name: 'Casa do Bosque', capacity: 4, price: 460, area: '46 m²', description: 'Para compartilhar bons dias, com dois ambientes e uma varanda generosa.', amenities: ['Dois quartos', 'Varanda', 'Wi-Fi', 'Copa'], art: 'bosque'}
];
export function fail(message, status = 400) { throw Object.assign(new Error(message), {status}); }
export function today() { return new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Sao_Paulo', year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()); }
export function dates(start, end, allowPast = false) {
  const valid = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) && Number.isFinite(Date.parse(v)) && new Date(v).toISOString().slice(0,10) === v;
  if (!valid(start) || !valid(end)) fail('Informe datas válidas.');
  if (end <= start) fail('O check-out deve ser depois do check-in.');
  if (!allowPast && start < today()) fail('O check-in não pode estar no passado.');
  const nights = (Date.parse(end) - Date.parse(start)) / 86400000;
  if (nights > 30) fail('A demonstração aceita estadias de até 30 noites.');
  return nights;
}

