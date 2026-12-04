import React, {useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {request, availabilityPath} from './api.js';

const money = value => new Intl.NumberFormat('pt-BR', {style: 'currency', currency: 'BRL'}).format(value);
const today = new Intl.DateTimeFormat('en-CA', {timeZone:'America/Sao_Paulo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());

function App() {
  const [query, setQuery] = useState({check_in:'', check_out:'', guests:'2'});
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [receipt, setReceipt] = useState(null);
  const generation = useRef(0);
  const submitting = useRef(false);

  function change(event) {
    generation.current += 1;
    setQuery({...query, [event.target.name]:event.target.value});
    setResult(null); setSelected(null); setReceipt(null); setError(''); setBusy(false);
  }
  async function search(event) {
    event.preventDefault();
    const id = ++generation.current;
    const fields = new FormData(event.currentTarget);
    const snapshot = {check_in:String(fields.get('check_in') || ''),check_out:String(fields.get('check_out') || ''),guests:String(fields.get('guests') || '2')};
    if (!snapshot.check_in || !snapshot.check_out) { setError('Preencha as datas de entrada e saída.'); return; }
    setBusy(true); setError(''); setSelected(null); setReceipt(null); setResult(null);
    try {
      const data = await request(availabilityPath(snapshot));
      if (id === generation.current) setResult({...data, query:snapshot});
    } catch (error) {
      if (id === generation.current) setError(error instanceof TypeError ? 'Falha de conexão. Tente novamente.' : error.message);
    } finally { if (id === generation.current) setBusy(false); }
  }
  async function reserve(event) {
    event.preventDefault();
    if (submitting.current || !selected || !result) return;
    submitting.current = true;
    const fields = new FormData(event.currentTarget);
    setBusy(true); setError('');
    try {
      const saved = await request('/api/reservations', {
        ...result.query, guests:Number(result.query.guests), room_id:selected.id,
        name:fields.get('name'), email:fields.get('email'), phone:fields.get('phone')
      });
      setReceipt(saved); setSelected(null); setResult(null);
    } catch (error) {
      setError(error instanceof TypeError ? 'Conexão interrompida. O envio pode ter sido recebido; confira na administração antes de reenviar.' : error.message);
      if (error.status === 409) { setResult(null); setSelected(null); }
    } finally { submitting.current = false; setBusy(false); }
  }
  return <>
    <header><a href="/pousada/" className="brand">entre folhas<span>POUSADA · DEMONSTRAÇÃO</span></a><a href="/pousada/admin">Administração</a></header>
    <main>
      <section className="hero"><p className="eyebrow">UMA PAUSA NO SEU RITMO</p><h1>Escolha seus<br/>próximos dias de calma.</h1><p>Consulte as datas e encontre um espaço para desacelerar.</p></section>
      <aside className="notice">Ambiente de demonstração. Use apenas dados fictícios. Nenhuma cobrança ou mensagem será enviada.</aside>
      <form onSubmit={search} className="search" aria-label="Consultar disponibilidade">
        <fieldset disabled={submitting.current}>
          <label>Entrada<input name="check_in" aria-label="Entrada" type="date" min={today} required defaultValue="" onInput={change}/></label>
          <label>Saída<input name="check_out" aria-label="Saída" type="date" min={query.check_in || today} required defaultValue="" onInput={change}/></label>
          <label>Hóspedes<select name="guests" aria-label="Hóspedes" defaultValue="2" onChange={change}>{[1,2,3,4].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
          <button disabled={busy} type="submit">{busy ? 'Aguarde…' : 'Consultar disponibilidade'}</button>
        </fieldset>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {receipt && <section role="status" className="success"><h2>Solicitação registrada</h2><p>Protocolo <strong>{receipt.id}</strong> · Total {money(receipt.total)}</p><p>Status: pendente de confirmação pela administração. Não houve pagamento.</p></section>}
      {result && <section aria-label="Acomodações disponíveis"><h2>Sua estadia, do seu jeito</h2><p>{result.nights} noite(s). Disponibilidade sujeita à confirmação no envio.</p><div className="rooms">
        {result.rooms.map(room=><article key={room.id} className="room"><p className="eyebrow">ATÉ {room.capacity} PESSOAS · {room.area}</p><h3>{room.name}</h3><p>{room.description}</p><p>{room.amenities.join(' · ')}</p><strong>{money(room.total)} <small>pela estadia</small></strong><button type="button" disabled={!room.available || busy} onClick={()=>{setSelected(room);setError('');}}>{room.available ? 'Selecionar ' + room.name : 'Indisponível'}</button></article>)}
      </div></section>}
      {selected && <section className="reservation"><h2>Solicitar {selected.name}</h2><p>{money(selected.total)} · {result.nights} noite(s). Preço recalculado no servidor ao enviar.</p><form onSubmit={reserve} aria-label="Solicitar reserva"><fieldset disabled={busy}>
        <label>Nome fictício<input name="name" required minLength={2} maxLength={80} autoComplete="off" placeholder="Visitante Demonstração"/></label>
        <label>E-mail fictício<input name="email" type="email" required maxLength={120} autoComplete="off" placeholder="visitante@example.invalid"/></label>
        <label>Telefone fictício<input name="phone" type="tel" required minLength={8} maxLength={24} autoComplete="off" placeholder="00000000000"/></label>
        <button type="submit">{busy ? 'Enviando…' : 'Enviar solicitação demonstrativa'}</button>
      </fieldset></form></section>}
    </main><footer>Entre Folhas · Projeto fictício de reservas · <a href="/pousada/">Conheça a apresentação</a></footer>
  </>;
}
createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);
