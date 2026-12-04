export function shouldNotify(previous,next,actor){return !!previous&&next.revision>previous.revision&&next.lastActor!==actor;}
export async function notify(registration,title){await registration.showNotification('Lista atualizada',{body:`Há mudanças em ${title}. Abra a lista para conferir.`,tag:'shopping-update',icon:'/icon.svg'});}
