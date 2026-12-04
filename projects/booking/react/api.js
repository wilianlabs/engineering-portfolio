export async function request(path, body, fetcher = fetch) {
  const response = await fetcher(path, body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-Requested-With': 'pousada'},
    body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw Object.assign(new Error(data.error || 'Não foi possível concluir.'), {status: response.status});
  return data;
}
export function availabilityPath(query) {
  return '/api/rooms?' + new URLSearchParams(query).toString();
}
