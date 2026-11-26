import { useEffect, useState } from 'react';

export function NuevoAsunto({ personas, onClose, onCreate }) {
  const [titulo, setTitulo] = useState('');
  const [descripcion, setDescripcion] = useState('');
  const [paraQuien, setParaQuien] = useState('');
  const [resultado, setResultado] = useState('');
  const [paraCuando, setParaCuando] = useState('');
  const [elegidas, setElegidas] = useState(() => personas.map((persona) => persona.id));
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  useEffect(() => {
    document.getElementById('asunto-titulo')?.focus();
    function onKey(event) {
      if (event.key === 'Escape') onClose();
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  function toggle(id) {
    setElegidas((current) => (
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id]
    ));
  }

  async function onSubmit(event) {
    event.preventDefault();
    if (elegidas.length === 0) {
      setError('Elige al menos una persona.');
      return;
    }
    setPending(true);
    setError('');
    const [primero, ...resto] = elegidas;
    try {
      await onCreate({
        titulo,
        descripcion,
        para_quien: paraQuien,
        resultado,
        para_cuando: paraCuando || null,
        lleva: primero,
        personas: resto,
      });
    } catch (err) {
      setError(err.message);
      setPending(false);
    }
  }

  return (
    <div className="scrim" role="presentation">
      <form className="dialog dialog-wide" role="dialog" aria-labelledby="nuevo-asunto" onSubmit={onSubmit}>
        <h2 id="nuevo-asunto">Nuevo proyecto</h2>
        <p className="hint">
          El nombre no basta. Cuenta de qué se trata, para quién es y quién va a colaborar. En el mapa se dibuja una línea hacia cada persona marcada.
        </p>
        <label className="field">
          <span>Nombre del proyecto</span>
          <input id="asunto-titulo" maxLength={80} value={titulo} onChange={(event) => setTitulo(event.target.value)} required />
        </label>
        <label className="field">
          <span>De qué se trata</span>
          <textarea
            maxLength={800}
            rows={3}
            value={descripcion}
            onChange={(event) => setDescripcion(event.target.value)}
            required
          />
        </label>
        <label className="field">
          <span>Para quién es</span>
          <input
            maxLength={120}
            value={paraQuien}
            placeholder="Cliente, área o persona. Puedes dejarlo vacío."
            onChange={(event) => setParaQuien(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Qué se quiere lograr</span>
          <input
            maxLength={200}
            value={resultado}
            placeholder="Cómo se sabe que ya quedó. Puedes dejarlo vacío."
            onChange={(event) => setResultado(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Para cuándo</span>
          <input type="date" value={paraCuando} onChange={(event) => setParaCuando(event.target.value)} />
        </label>
        {personas.length === 1 ? (
          <p className="hint">Por ahora participa {personas[0].nombre}. Cuando invites a alguien más, podrás elegir quién entra en cada proyecto.</p>
        ) : (
          <fieldset className="checks">
            <legend>Quién colabora</legend>
            {personas.map((persona) => (
              <label key={persona.id} className="checkline">
                <input
                  type="checkbox"
                  checked={elegidas.includes(persona.id)}
                  onChange={() => toggle(persona.id)}
                />
                <span>{persona.nombre}</span>
              </label>
            ))}
          </fieldset>
        )}
        {error && <p className="error" role="alert">{error}</p>}
        <div className="dialog-actions">
          <button className="quiet" type="button" onClick={onClose}>Cancelar</button>
          <button className="primary" type="submit" disabled={pending}>{pending ? 'Creando…' : 'Crear proyecto'}</button>
        </div>
      </form>
    </div>
  );
}

export function BorrarProyecto({ titulo, onClose, onDelete }) {
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') onClose();
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  async function onSubmit(event) {
    event.preventDefault();
    setPending(true);
    setError('');
    try {
      await onDelete();
    } catch (err) {
      setError(err.message);
      setPending(false);
    }
  }

  return (
    <div className="scrim" role="presentation">
      <form className="dialog" role="dialog" aria-labelledby="borrar-titulo" onSubmit={onSubmit}>
        <h2 id="borrar-titulo">Borrar proyecto</h2>
        <p className="hint">
          Se borra {titulo}, con su conversación, sus correos y sus archivos. No se puede deshacer.
        </p>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="dialog-actions">
          <button className="quiet" type="button" onClick={onClose}>Cancelar</button>
          <button className="primary" type="submit" disabled={pending}>
            {pending ? 'Borrando…' : 'Borrar'}
          </button>
        </div>
      </form>
    </div>
  );
}

export function Invitar({ onClose, onInvite }) {
  const [nombre, setNombre] = useState('');
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [enlace, setEnlace] = useState('');
  const [nota, setNota] = useState('');
  const [copiado, setCopiado] = useState(false);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    document.getElementById('invitar-nombre')?.focus();
    function onKey(event) {
      if (event.key === 'Escape') onClose();
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  async function onSubmit(event) {
    event.preventDefault();
    setPending(true);
    setError('');
    try {
      const result = await onInvite({ nombre, email });
      setEnlace(result.enlace || '');
      setNota(result.detail || '');
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="scrim" role="presentation">
      <form className="dialog" role="dialog" aria-labelledby="invitar-titulo" onSubmit={onSubmit}>
        <h2 id="invitar-titulo">Invitar</h2>
        <p className="hint">
          El enlace caduca en 24 horas y sirve una sola vez. Quien lo abre elige su usuario y su contraseña, y ve el código del autenticador en esa misma página.
        </p>
        <label className="field">
          <span>Nombre</span>
          <input id="invitar-nombre" maxLength={80} value={nombre} onChange={(event) => setNombre(event.target.value)} required />
        </label>
        <label className="field">
          <span>Correo</span>
          <input type="email" autoComplete="off" value={email} onChange={(event) => setEmail(event.target.value)} required />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        {enlace && (
          <label className="field">
            <span>Enlace de un solo uso</span>
            <input id="invitar-enlace" readOnly value={enlace} onFocus={(event) => event.target.select()} />
            <span className="hint">{nota} Ábrelo en una ventana privada. Si lo abres en esta, la sesión pasa a la cuenta nueva.</span>
            <button
              className="quiet"
              type="button"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(enlace);
                  setCopiado(true);
                } catch {
                  document.getElementById('invitar-enlace')?.select();
                }
              }}
            >
              {copiado ? 'Enlace copiado' : 'Copiar enlace'}
            </button>
          </label>
        )}
        <div className="dialog-actions">
          <button className="quiet" type="button" onClick={onClose}>{enlace ? 'Cerrar' : 'Cancelar'}</button>
          {!enlace && (
            <button className="primary" type="submit" disabled={pending}>
              {pending ? 'Enviando…' : 'Enviar invitación'}
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
