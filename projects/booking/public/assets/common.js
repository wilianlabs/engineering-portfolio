export const money = value => new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL',maximumFractionDigits:0}).format(value);
export const dateBR = value => value.split('-').reverse().join('/');
export const escapeHTML = value => String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
export async function api(url, options={}) {
  const response=await fetch(url,{...options,headers:{'Content-Type':'application/json','X-Requested-With':'pousada',...options.headers}});
  const result=await response.json();
  if(!response.ok) throw Object.assign(new Error(result.error || 'Não foi possível concluir.'),{status:response.status});
  return result;
}
export function message(element, value, error=false) {element.textContent=value;element.classList.toggle('error',error);}
