import { useEffect, useState } from 'react';
import { cuando } from '../format';
import { useWorkspace } from '../workspace';

export function Correo() {
  const { inbox, asuntos, selected, setSelected, enviarCorreo, marcarLeido } = useWorkspace();
  const [openId, setOpenId] = useState(null);
  const [titulo, setTitulo] = useState('');
  const [cuerpo, setCuerpo] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const asuntoId = selected?.kind === 'asunto' ? selected.id : null;
  const abierto = asuntos.find((item) => item.id === asuntoId);
  const current = inbox.find((item) => item.id === openId)
    || inbox.find((item) => item.asunto.id === asuntoId)
    || null;

  useEffect(() => {
    if (current && !current.leido) marcarLeido(current.id);
  }, [current, marcarLeido]);

  async function onSubmit(event) {
    event.preventDefault();
    if (!asuntoId) {
      setError('Elige el proyecto donde queda este correo.');
      return;
    }
    setPending(true);
    setError('');
    try {
      await enviarCorreo(asuntoId, { titulo, cuerpo });
      setTitulo('');
      setCuerpo('');
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="split thread">
      <div className="index" aria-label="Correos">
        {inbox.length === 0 && <p className="sub">El correo aparece cuando una decisión tiene que quedar registrada.</p>}
        {inbox.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.leido ? undefined : 'unread'}
            aria-pressed={current?.id === item.id}
            onClick={() => {
              setOpenId(item.id);
              setSelected({ kind: 'asunto', id: item.asunto.id });
            }}
          >
            <span>{item.titulo}</span>
            <span className="meta">{item.asunto.titulo} · {item.leido ? 'leído' : 'sin leer'}</span>
          </button>
        ))}
      </div>
      <div className="column">
        {current ? (
          <article>
            <p className="kicker">{current.asunto.titulo}</p>
            <h2>{current.titulo}</h2>
            <p className="meta">De {current.autor.nombre} · {cuando(current.creado)}</p>
            <p className="body">{current.cuerpo}</p>
          </article>
        ) : (
          <p className="sub">Elige un correo, o escribe el primero.</p>
        )}
        <form className="composer" onSubmit={onSubmit}>
          <h3>Nuevo correo</h3>
          <p className="hint">
            {abierto ? `Se guarda en ${abierto.titulo}.` : 'Elige un proyecto en el mapa antes de escribir.'}
          </p>
          <label className="field">
            <span>Título</span>
            <input maxLength={140} value={titulo} onChange={(event) => setTitulo(event.target.value)} required />
          </label>
          <label className="field">
            <span>Cuerpo</span>
            <textarea maxLength={8000} value={cuerpo} onChange={(event) => setCuerpo(event.target.value)} required />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="primary" type="submit" disabled={pending || !asuntoId}>
            {pending ? 'Enviando…' : 'Enviar correo'}
          </button>
        </form>
      </div>
    </div>
  );
}
