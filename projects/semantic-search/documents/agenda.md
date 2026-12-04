# Agenda de visitas

Agendamentos reservam um horário para uma visita. Duas reservas não podem ocupar o mesmo intervalo do recurso. A validação de conflitos ocorre dentro de uma transação para impedir concorrência entre solicitações simultâneas.

Cancelar uma visita altera o estado do agendamento e preserva seu histórico. O usuário consulta apenas suas reservas. A confirmação informa o horário e o recurso reservado.
