import { useEffect, useRef, useState } from 'react';
import { cuando } from '../format';
import { useWorkspace } from '../workspace';
import { Avatar, Pips } from './Constelacion';

export function Chat() {
  const { asuntos, selected, detail, setSelected, enviarMensaje } = useWorkspace();
  const [cuerpo, setCuerpo] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const logRef = useRef(null);
  const asuntoId = selected?.kind === 'asunto' ? selected.id : null;
  const mensajes = detail?.id === asuntoId ? detail.mensajes : [];

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [mensajes.length, asuntoId]);

  async function onSubmit(event) {
    event.preventDefault();
    if (!asuntoId || !cuerpo.trim()) return;
    setPending(true);
    setError('');
    try {
      await enviarMensaje(asuntoId, cuerpo);
      setCuerpo('');
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="split thread">
      <div className="index" aria-label="Proyectos">
        <p className="kicker">Proyectos</p>
        {asuntos.length === 0 && <p className="sub">Crea un proyecto en el mapa para empezar a escribir.</p>}
        {asuntos.map((asunto) => (
          <button
            key={asunto.id}
            type="button"
            aria-pressed={asunto.id === asuntoId}
            onClick={() => setSelected({ kind: 'asunto', id: asunto.id })}
          >
            <span className="title-row">
              <Pips personas={asunto.personas} />
              <span>{asunto.titulo}</span>
            </span>
            <span className="meta">{cuando(asunto.actualizado)}</span>
          </button>
        ))}
      </div>
      <div className="column">
        {!asuntoId && <p className="sub">Elige un proyecto en la lista de la izquierda.</p>}
        {asuntoId && (
          <>
            <h2>{detail?.id === asuntoId ? detail.titulo : 'Abriendo…'}</h2>
            <ol className="log plain" ref={logRef}>
              {mensajes.map((mensaje) => (
                <li key={mensaje.id} className="msg">
                  <Avatar tono={mensaje.autor.tono} nombre={mensaje.autor.nombre} />
                  <div>
                    <p className="who">{mensaje.autor.nombre} <time>{cuando(mensaje.creado)}</time></p>
                    <p>{mensaje.cuerpo}</p>
                  </div>
                </li>
              ))}
            </ol>
            <form className="composer" onSubmit={onSubmit}>
              <label className="sr" htmlFor="mensaje">Mensaje</label>
              <textarea
                id="mensaje"
                value={cuerpo}
                maxLength={4000}
                placeholder="Escribe a los del proyecto"
                onChange={(event) => setCuerpo(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) onSubmit(event);
                }}
              />
              {error && <p className="error" role="alert">{error}</p>}
              <button className="primary" type="submit" disabled={pending || !cuerpo.trim()}>
                {pending ? 'Enviando…' : 'Enviar'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
