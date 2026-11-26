export function cuando(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

export function fecha(value) {
  if (!value) return '';
  const [year, month, day] = value.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  if (Number.isNaN(date.getTime())) return '';
  return new Intl.DateTimeFormat('es-MX', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
}

export function peso(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function lista(items) {
  if (items.length < 2) return items[0] || '';
  if (items.length === 2) return `${items[0]} y ${items[1]}`;
  return `${items.slice(0, -1).join(', ')} y ${items[items.length - 1]}`;
}

export function frasePersona(persona, asuntos) {
  const lleva = [];
  const comparte = [];
  asuntos.forEach((asunto) => {
    const dentro = asunto.personas.some((item) => item.id === persona.id);
    if (!dentro) return;
    if (asunto.lleva?.id === persona.id) lleva.push(asunto.titulo);
    else comparte.push(asunto.titulo);
  });
  const parts = [];
  if (lleva.length) parts.push(`Lleva ${lista(lleva)}.`);
  if (comparte.length) parts.push(`Comparte ${lista(comparte)}.`);
  return parts.join(' ') || 'Todavía no está en un proyecto.';
}

export function fraseAsunto(asunto) {
  const nombres = (asunto.personas || []).map((persona) => persona.nombre);
  if (asunto.compartido) {
    if (nombres.length <= 1) return nombres[0] ? `Participa ${nombres[0]}.` : 'Todavía no tiene personas.';
    return 'Participan todas las personas.';
  }
  if (asunto.lleva && nombres.length > 1) {
    const otros = nombres.filter((nombre) => nombre !== asunto.lleva.nombre);
    return otros.length
      ? `Lo lleva ${asunto.lleva.nombre}, con ${lista(otros)}.`
      : `Lo lleva ${asunto.lleva.nombre}.`;
  }
  return nombres.length ? `Lo llevan ${lista(nombres)}.` : 'Todavía no tiene personas.';
}
