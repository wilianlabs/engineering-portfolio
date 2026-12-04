# Contrato HTTP — Entre Folhas 2.0.0

Base local `http://localhost:3000`. Todas as mutações exigem JSON e `X-Requested-With: pousada`; navegador usa cookie same-origin. Erros: `{ "error": "mensagem" }`, 400 inválido, 401 sessão ausente, 403 origem, 404 registro ausente/alheio, 409 conflito/versão, 429 limite.

| Método/rota | Entrada | Resultado/acesso |
|---|---|---|
| POST /api/account/register | name, email, password (12–128) | 201, dados públicos da conta + cookie |
| POST /api/account/login | email, password | 200 + novo cookie |
| GET /api/account/me | — | conta autenticada |
| POST /api/account/logout | {} | revoga sessão, 200 |
| GET /api/appointments | — | `{appointments:[]}`, somente titular |
| POST /api/appointments | starts_at, ends_at em UTC ISO | 201 com id, horários, status e version |
| GET /api/appointments/:id | — | registro do titular |
| PATCH /api/appointments/:id | starts_at, ends_at, version | 200; incrementa versão |
| DELETE /api/appointments/:id | version | 200; cancelamento lógico |
| GET /api/admin/mail | — | jobs e mailbox; sessão administrativa |

Exemplo em PowerShell (dados exclusivamente fictícios):

```powershell
$base = 'http://localhost:3000'
$headers = @{'X-Requested-With'='pousada'}
$payload = @{name='Visitante Exemplo';email='manual@example.invalid';password='senha-apenas-demonstracao'} | ConvertTo-Json
Invoke-RestMethod "$base/api/account/register" -Method Post -Headers $headers -ContentType 'application/json' -Body $payload -SessionVariable agendaSession
$visit = @{starts_at='2032-10-10T13:00:00Z';ends_at='2032-10-10T14:00:00Z'} | ConvertTo-Json
$savedVisit = Invoke-RestMethod "$base/api/appointments" -Method Post -Headers $headers -ContentType 'application/json' -Body $visit -WebSession $agendaSession
Invoke-RestMethod "$base/api/appointments" -WebSession $agendaSession
$cancel = @{version=$savedVisit.version} | ConvertTo-Json
Invoke-RestMethod "$base/api/appointments/$($savedVisit.id)" -Method Delete -Headers $headers -ContentType 'application/json' -Body $cancel -WebSession $agendaSession
Invoke-RestMethod "$base/api/account/logout" -Method Post -Headers $headers -ContentType 'application/json' -Body '{}' -WebSession $agendaSession
```

Escolha datas futuras se executar depois do exemplo. Não use esta senha em contas reais. Cadastro existente retorna 409; use login ou outro e-mail fictício. Interface pública em `/pousada/agenda` evita precisar de shell.

Rotas preservadas: GET `/api/rooms?check_in=AAAA-MM-DD&check_out=AAAA-MM-DD&guests=2`; POST `/api/reservations` com room_id, check_in, check_out, guests, name, email, phone; POST `/api/login` com password administrativo; GET `/api/admin/state`; PATCH `/api/admin/reservations/:id` com status; POST `/api/admin/blocks` com room_id, check_in, check_out, reason; DELETE `/api/admin/blocks/:id`; POST `/api/admin/logout`. Sessão administrativa não é sessão de cliente. Reservas de hospedagem públicas não ganham proprietário retroativamente; são consultadas só pela administração.
