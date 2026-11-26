import { useEffect, useState } from 'react';
import { api } from '../api';

const ESTADO = {
  administrador: 'Administrador',
  activo: 'Con acceso',
  suspendido: 'Sin acceso',
  invitacion: 'Invitación pendiente',
};

export function Personas({ onChange }) {
  const [cuentas, setCuentas] = useState([]);
  const [error, setError] = useState('');
  const [confirm, setConfirm] = useState(null);
  const [pending, setPending] = useState(false);

  async function cargar() {
    const data = await api('/api/auth/cuentas/');
    setCuentas(data.cuentas);
  }

  useEffect(() => {
    let alive = true;
    cargar().catch((err) => {
      if (alive) setError(err.message);
    });
    return () => {
      alive = false;
    };
  }, []);

  async function ejecutar() {
    if (!confirm) return;
    setPending(true);
    setError('');
    try {
      if (confirm.accion === 'borrar') {
        await api(`/api/auth/cuentas/${confirm.id}/`, { method: 'DELETE' });
      } else if (confirm.accion === 'acceso') {
        await api(`/api/auth/cuentas/${confirm.id}/acceso/`, {
          method: 'POST',
          body: { activo: confirm.activo },
        });
      } else if (confirm.accion === 'autenticador') {
        await api(`/api/auth/cuentas/${confirm.id}/autenticador/`, { method: 'POST', body: {} });
      }
      await cargar();
      await onChange();
      setConfirm(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="people" aria-label="Personas">
      <p className="guide">
        Aquí ves quién tiene acceso. Quitar acceso cierra su sesión. Borrar lo saca del mapa y deja lo escrito como «Persona eliminada».
      </p>
      {error && <p className="error" role="alert">{error}</p>}
      {cuentas.map((cuenta) => (
        <article className="person-card" key={cuenta.id}>
          <div className="who">
            <h2>{cuenta.nombre}</h2>
            {cuenta.tu && <span className="meta">Tú</span>}
          </div>
          <p className="meta">
            {cuenta.username} · {cuenta.email} · {ESTADO[cuenta.estado] || cuenta.estado}
            {' · '}
            {cuenta.autenticador ? 'Autenticador conectado' : 'Sin autenticador'}
            {' · '}
            {cuenta.proyectos === 1 ? '1 proyecto' : `${cuenta.proyectos} proyectos`}
          </p>
          {!cuenta.tu && cuenta.estado !== 'administrador' && (
            <div className="person-actions">
              {cuenta.estado === 'activo' && (
                <button
                  type="button"
                  className="quiet"
                  onClick={() => setConfirm({
                    accion: 'acceso',
                    activo: false,
                    id: cuenta.id,
                    nombre: cuenta.nombre,
                    texto: `${cuenta.nombre} no podrá entrar. Sus mensajes siguen con su nombre y sale de los proyectos.`,
                    boton: 'Quitar acceso',
                  })}
                >
                  Quitar acceso
                </button>
              )}
              {cuenta.estado === 'suspendido' && (
                <button
                  type="button"
                  className="quiet"
                  onClick={() => setConfirm({
                    accion: 'acceso',
                    activo: true,
                    id: cuenta.id,
                    nombre: cuenta.nombre,
                    texto: `${cuenta.nombre} vuelve a poder entrar con su usuario, su contraseña y el autenticador.`,
                    boton: 'Devolver acceso',
                  })}
                >
                  Devolver acceso
                </button>
              )}
              {cuenta.autenticador && (
                <button
                  type="button"
                  className="quiet"
                  onClick={() => setConfirm({
                    accion: 'autenticador',
                    id: cuenta.id,
                    nombre: cuenta.nombre,
                    texto: `La próxima vez que ${cuenta.nombre} entre, tendrá que escanear un código nuevo. La sesión actual se cierra.`,
                    boton: 'Reiniciar autenticador',
                  })}
                >
                  Reiniciar autenticador
                </button>
              )}
              <button
                type="button"
                className="quiet danger"
                onClick={() => setConfirm({
                  accion: 'borrar',
                  id: cuenta.id,
                  nombre: cuenta.nombre,
                  texto: `Se borra a ${cuenta.nombre}. Deja de entrar y desaparece del mapa. Lo que escribió queda como «Persona eliminada».`,
                  boton: 'Borrar',
                })}
              >
                Borrar
              </button>
            </div>
          )}
        </article>
      ))}
      {confirm && (
        <div className="scrim" role="presentation">
          <form
            className="dialog"
            role="dialog"
            aria-labelledby="cuenta-accion"
            onSubmit={(event) => {
              event.preventDefault();
              ejecutar();
            }}
          >
            <h2 id="cuenta-accion">{confirm.boton}</h2>
            <p className="hint">{confirm.texto}</p>
            <div className="dialog-actions">
              <button className="quiet" type="button" onClick={() => setConfirm(null)} disabled={pending}>
                Cancelar
              </button>
              <button className="primary" type="submit" disabled={pending}>
                {pending ? 'Guardando…' : confirm.boton}
              </button>
            </div>
          </form>
        </div>
      )}
    </section>
  );
}
