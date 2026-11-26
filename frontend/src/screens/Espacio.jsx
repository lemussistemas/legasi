import { useState } from 'react';
import { useAuth } from '../auth';
import { useWorkspace, WorkspaceProvider } from '../workspace';
import { Archivos } from './Archivos';
import { Chat } from './Chat';
import { Constelacion, FichaProyecto, Pips } from './Constelacion';
import { Correo } from './Correo';
import { Avisos } from './Avisos';
import { BorrarProyecto, Invitar, NuevoAsunto } from './Dialogos';
import { Personas } from './Personas';

const VISTAS = [
  ['cielo', 'Mapa'],
  ['chat', 'Conversación'],
  ['correo', 'Correo'],
  ['archivos', 'Archivos'],
];

const GUIA = {
  cielo: 'Haz clic en un planeta para ver su nombre y lo que tiene dentro. La simbología está debajo del mapa.',
  chat: 'Escribe aquí con las personas del proyecto abierto. Cambia de proyecto con Anterior y Siguiente, o con la lista.',
  correo: 'El correo queda guardado en el proyecto. Sirve cuando una decisión tiene que quedar por escrito.',
  archivos: 'Los documentos se guardan en el proyecto abierto. PDF, Office, imagen o texto.',
  personas: 'Aquí ves quién tiene acceso. Quitar acceso cierra su sesión. Borrar lo saca del mapa y deja lo escrito como «Persona eliminada».',
};

export function Espacio() {
  return (
    <WorkspaceProvider>
      <Shell />
    </WorkspaceProvider>
  );
}

function Shell() {
  const { user, logout } = useAuth();
  const workspace = useWorkspace();
  const [vista, setVista] = useState('cielo');
  const [dialog, setDialog] = useState(null);
  const [leaving, setLeaving] = useState(false);
  const [personasKey, setPersonasKey] = useState(0);

  const abierto = workspace.asuntos.find(
    (item) => workspace.selected?.kind === 'asunto' && item.id === workspace.selected.id,
  );
  const astronauta = workspace.personas.find(
    (item) => workspace.selected?.kind === 'persona' && item.id === workspace.selected.id,
  );
  const indice = abierto ? workspace.asuntos.findIndex((item) => item.id === abierto.id) : -1;
  const anterior = indice > 0 ? workspace.asuntos[indice - 1] : null;
  const siguiente = indice >= 0 && indice < workspace.asuntos.length - 1
    ? workspace.asuntos[indice + 1]
    : null;

  function abrirProyecto(asunto) {
    if (!asunto) return;
    workspace.setSelected({ kind: 'asunto', id: asunto.id });
  }

  async function salir() {
    setLeaving(true);
    try {
      await logout();
    } catch (err) {
      workspace.setError(err.message);
      setLeaving(false);
    }
  }

  return (
    <main className="app">
      <header className="top">
        <div className="brand">
          <h1 className="wordmark">Proyectos</h1>
          <div className="tabs" role="tablist" aria-label="Vistas">
            {VISTAS.map(([id, label]) => (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={vista === id}
                onClick={() => setVista(id)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="top-actions">
          <Avisos />
          <button type="button" className="quiet" onClick={() => setDialog('asunto')}>Nuevo proyecto</button>
          {user.role === 'admin' && (
            <button type="button" className="quiet" onClick={() => setDialog('invitar')}>
              Invitar
            </button>
          )}
          {user.role === 'admin' && (
            <button
              type="button"
              className="quiet"
              aria-pressed={vista === 'personas'}
              onClick={() => setVista('personas')}
            >
              Personas
            </button>
          )}
          <span className="chip">
            <span className={`swatch tone-${user.tono ?? 'n'}`} aria-hidden="true" />
            {user.nombre}
          </span>
          <button type="button" className="quiet" onClick={salir} disabled={leaving}>Salir</button>
        </div>
      </header>
      {workspace.ready && vista !== 'personas' && (
        <div className="orient">
          <p className="guide">{GUIA[vista]}</p>
          <div className="switcher">
            <button type="button" className="step" onClick={() => abrirProyecto(anterior)} disabled={!anterior}>
              Anterior
            </button>
            <p className="now">
              {abierto ? (
                <>
                  <Pips personas={abierto.personas} />
                  Proyecto abierto: <strong>{abierto.titulo}</strong>
                  <span className="meta">{indice + 1} de {workspace.asuntos.length}</span>
                </>
              ) : astronauta ? (
                <>
                  <span className={`pip tone-${astronauta.tono ?? 'n'}`} aria-hidden="true" />
                  Astronauta: <strong>{astronauta.nombre}</strong>
                </>
              ) : (
                'Ningún proyecto abierto.'
              )}
            </p>
            <button
              type="button"
              className="step"
              onClick={() => abrirProyecto(siguiente || workspace.asuntos[0])}
              disabled={abierto ? !siguiente : workspace.asuntos.length === 0}
            >
              Siguiente
            </button>
            {abierto && (
              <button type="button" className="quiet danger" onClick={() => setDialog('borrar')}>
                Borrar proyecto
              </button>
            )}
          </div>
          {abierto && vista !== 'cielo' && <FichaProyecto asunto={abierto} />}
        </div>
      )}
      {workspace.error && (
        <p className="error" role="alert">
          {workspace.error}
          <button type="button" className="quiet" onClick={workspace.refresh}>Reintentar</button>
        </p>
      )}
      {!workspace.ready && <p className="pending">Abriendo el espacio…</p>}
      {workspace.ready && vista === 'cielo' && (
        <Constelacion onCreate={() => setDialog('asunto')} onOpen={setVista} />
      )}
      {workspace.ready && vista === 'chat' && <Chat />}
      {workspace.ready && vista === 'correo' && <Correo />}
      {workspace.ready && vista === 'archivos' && <Archivos />}
      {workspace.ready && vista === 'personas' && user.role === 'admin' && (
        <Personas key={personasKey} onChange={workspace.refresh} />
      )}
      {dialog === 'asunto' && (
        <NuevoAsunto
          personas={workspace.personas}
          onClose={() => setDialog(null)}
          onCreate={async (body) => {
            await workspace.crearAsunto(body);
            setVista('cielo');
            setDialog(null);
          }}
        />
      )}
      {dialog === 'borrar' && abierto && (
        <BorrarProyecto
          titulo={abierto.titulo}
          onClose={() => setDialog(null)}
          onDelete={async () => {
            await workspace.borrarAsunto(abierto.id);
            setDialog(null);
          }}
        />
      )}
      {dialog === 'invitar' && (
        <Invitar
          onClose={() => {
            setDialog(null);
            setPersonasKey((value) => value + 1);
          }}
          onInvite={workspace.invitar}
        />
      )}
    </main>
  );
}
