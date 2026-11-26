import { useEffect, useState } from 'react';
import { cuando, fecha, fraseAsunto, frasePersona, peso } from '../format';
import { useWorkspace } from '../workspace';

function nodeBright(node, selected, asuntos) {
  if (!selected) return false;
  if (node.kind === selected.kind && node.id === selected.id) return true;
  if (selected.kind === 'asunto' && node.kind === 'persona') {
    const asunto = asuntos.find((item) => item.id === selected.id);
    return Boolean(asunto?.personas.some((person) => person.id === node.id));
  }
  if (selected.kind === 'persona' && node.kind === 'asunto') {
    const asunto = asuntos.find((item) => item.id === node.id);
    return Boolean(asunto?.personas.some((person) => person.id === selected.id));
  }
  return false;
}

function Astronauta() {
  return (
    <svg className="astronaut" viewBox="0 0 56 74" aria-hidden="true">
      <path className="pack" d="M4 30h11v18.5c0 1.4-1.1 2.5-2.5 2.5H6.5C5.1 51 4 49.9 4 48.5V30z" />
      <path className="suit" d="M16 52h7.2v14.2c0 .9-.7 1.6-1.6 1.6h-4c-.9 0-1.6-.7-1.6-1.6V52z" />
      <path className="suit" d="M27.2 52H34v14.2c0 .9-.7 1.6-1.6 1.6h-3.6c-.9 0-1.6-.7-1.6-1.6V52z" />
      <path className="boot" d="M15.2 64.6h8.4v3.6c0 .8-.6 1.4-1.4 1.4h-5.6c-.8 0-1.4-.6-1.4-1.4v-3.6z" />
      <path className="boot" d="M26.4 64.6h8.4v3.6c0 .8-.6 1.4-1.4 1.4h-5.6c-.8 0-1.4-.6-1.4-1.4v-3.6z" />
      <path className="suit" d="M15 31.5h20.5c2.4 0 4 1.8 4 4.2V50c0 2.2-1.8 3.8-4 3.8H15.6c-2.3 0-4-1.6-4-3.8V35.7c0-2.4 1.5-4.2 3.4-4.2z" />
      <path className="suit" d="M16 35.2c-5.2 1.4-8.4 5.2-7.4 8.4.7 2.2 3 2 3.6.2 1.2-3.2 3.4-5.8 7-7 1.2-.4.4-1.6-3.2-1.6z" />
      <path className="suit" d="M36 34.6c5.6 1 8.6 4.8 7.6 8.2-.7 2.2-3 2-3.8 0-1.4-3.2-3.6-5.8-7.2-6.8-1.4-.4-.4-1.6 3.4-1.4z" />
      <rect className="panel" x="20.2" y="36.2" width="12.2" height="8.2" rx="1.2" />
      <rect className="lamp" x="22.2" y="38.2" width="2.6" height="2.6" />
      <rect className="lamp" x="26.2" y="38.2" width="2.6" height="2.6" />
      <circle className="helmet" cx="28" cy="16.5" r="13" />
      <circle className="visor" cx="28" cy="17.2" r="8.6" />
      <circle className="glint" cx="24.6" cy="13.6" r="2.1" />
    </svg>
  );
}

export function Pips({ personas }) {
  if (!personas?.length) return null;
  return (
    <span className="pips" aria-hidden="true">
      {personas.map((persona) => (
        <span key={persona.id} className={`pip tone-${persona.tono ?? 'n'}`} />
      ))}
    </span>
  );
}

function diametro(asunto) {
  const base = Number(asunto.tamano) || 10;
  return 40 + Math.min(18, Math.max(0, base - 10) * 2);
}

function marco(cuerpo, kind) {
  if (!cuerpo) return undefined;
  const zoom = kind === 'persona' ? 1.06 : 1.08;
  const pull = zoom * 0.58;
  const x = ((50 - cuerpo.x) * pull).toFixed(2);
  const y = ((46 - cuerpo.y) * pull).toFixed(2);
  return `translate(${x}%, ${y}%) scale(${zoom})`;
}

function orbitas(asuntos) {
  const radios = [];
  asuntos.forEach((asunto) => {
    const radio = Math.hypot(asunto.x - 50, asunto.y - 46);
    if (radio < 8) return;
    if (radios.some((item) => Math.abs(item - radio) < 5)) return;
    radios.push(Number(radio.toFixed(2)));
  });
  return radios;
}

export function Constelacion({ onCreate, onOpen }) {
  const { asuntos, personas, selected, detail, setSelected, marcarLeido } = useWorkspace();
  const [entra, setEntra] = useState(false);
  const chosen = selected?.kind === 'asunto'
    ? asuntos.find((item) => item.id === selected.id)
    : selected?.kind === 'persona'
      ? personas.find((item) => item.id === selected.id)
      : null;

  useEffect(() => {
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce) {
      setEntra(true);
      return undefined;
    }
    const frame = requestAnimationFrame(() => setEntra(true));
    return () => cancelAnimationFrame(frame);
  }, []);
  const radios = orbitas(asuntos);
  const radar = selected?.kind === 'persona';
  const lines = asuntos.flatMap((asunto) => (
    asunto.personas.map((person) => {
      const hot = nodeBright({ kind: 'asunto', id: asunto.id }, selected, asuntos)
        && nodeBright({ kind: 'persona', id: person.id }, selected, asuntos);
      return {
        key: `${asunto.id}-${person.id}`,
        x1: asunto.x,
        y1: asunto.y,
        x2: person.x,
        y2: person.y,
        hot,
        tono: person.tono ?? 'n',
      };
    })
  ));

  useEffect(() => {
    if (!detail || selected?.kind !== 'asunto' || detail.id !== selected.id) return;
    detail.correos.filter((item) => !item.leido).forEach((item) => marcarLeido(item.id));
  }, [detail, selected, marcarLeido]);

  return (
    <>
    <div className="map-page">
        <div className={`sky${selected ? ' is-focused' : ''}${radar ? ' is-radar' : ''}`}>
          <div className="stars" aria-hidden="true" />
          <div className="sky-stage" style={entra ? { transform: marco(chosen, selected?.kind) } : undefined}>
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            {radios.map((radio) => (
              <circle key={radio} className="orbit" cx="50" cy="46" r={radio} />
            ))}
            {lines.map((line) => (
              <line
                key={line.key}
                className={`tone-${line.tono}${line.hot ? ' is-hot' : ''}${radar && line.hot ? ' is-route' : ''}${selected && !line.hot ? ' is-dim' : ''}`}
                x1={line.x1}
                y1={line.y1}
                x2={line.x2}
                y2={line.y2}
              />
            ))}
          </svg>
          {asuntos.length > 0 && <span className="sun" role="img" aria-label="Sol, centro del espacio" />}
          {personas.map((person) => {
            const quiet = selected && !nodeBright({ kind: 'persona', id: person.id }, selected, asuntos);
            return (
              <button
                key={person.id}
                type="button"
                className={`star person tone-${person.tono ?? 'n'}${quiet ? ' is-dim' : ''}`}
                style={{ left: `${person.x}%`, top: `${person.y}%` }}
                aria-label={person.nombre}
                aria-pressed={selected?.kind === 'persona' && selected.id === person.id}
                onClick={() => setSelected({ kind: 'persona', id: person.id })}
              >
                <Astronauta />
                <span className={`star-name${person.y < 18 ? '' : ' is-above'}`}>{person.nombre}</span>
              </button>
            );
          })}
          {asuntos.map((asunto) => {
            const quiet = selected && !nodeBright({ kind: 'asunto', id: asunto.id }, selected, asuntos);
            return (
              <button
                key={asunto.id}
                type="button"
                className={`star planet${quiet ? ' is-dim' : ''}`}
                style={{ left: `${asunto.x}%`, top: `${asunto.y}%`, width: diametro(asunto), height: diametro(asunto) }}
                aria-pressed={selected?.kind === 'asunto' && selected.id === asunto.id}
                aria-label={asunto.titulo}
                onClick={() => setSelected({ kind: 'asunto', id: asunto.id })}
              >
                <span className="planet-body" />
                {asunto.sin_leer && <span className="mailmark" />}
              </button>
            );
          })}
          </div>
          {asuntos.length === 0 && (
            <div className="sky-empty">
              <p>Todavía no hay planetas. Crea el primer proyecto y aparecerá en órbita, unido a las personas que participen.</p>
              <button type="button" className="primary" onClick={onCreate}>Crear el primer proyecto</button>
            </div>
          )}
          <div className="vignette" aria-hidden="true" />
        </div>
      <aside className="detail" aria-live="polite">
        <Detalle onCreate={onCreate} onOpen={onOpen} />
      </aside>
      <Simbologia />
    </div>
    </>
  );
}

const FILAS = [
  ['grupo', 'El espacio'],
  ['Sol', 'Cliente, área o meta', 'El color dice la salud o la prioridad.', 'El centro sí. El color, aún no.'],
  ['Planeta', 'Proyecto', 'El tamaño es el alcance. El color es el estado: verde en curso, naranja retrasado, frío en pausa.', 'El tamaño sí. El color, aún no.'],
  ['Órbita', 'Camino del planeta', 'La elipse alrededor del sol.', 'Sí.'],
  ['Distancia al sol', 'Prioridad o fecha de entrega', 'Más cerca del sol, más urgente.', 'Aún no.'],
  ['Anillo', 'Contrato o fase que sigue', 'Mantenimiento, soporte o un presupuesto que se repite.', 'Aún no.'],
  ['Luna', 'Hito, sprint o entregable', 'Orbita el planeta. Encendida cuando ya se aprobó.', 'Aún no.'],
  ['Satélite', 'Seguimiento del proyecto', 'Da vueltas al planeta sin ser un entregable: un reporte, un sistema o un proveedor.', 'Aún no.'],
  ['grupo', 'Las personas'],
  ['Astronauta', 'Persona', 'El lugar dice en qué proyecto está trabajando.', 'Sí.'],
  ['Traje', 'Rol', 'El color distingue el oficio: liderazgo, desarrollo, diseño u operación.', 'Aún no. Hoy la mochila usa el color de la persona.'],
  ['Propulsor', 'Carga de trabajo', 'Más fuego, más ocupación. Quieto, tiene capacidad libre.', 'Aún no.'],
  ['Línea', 'Participación', 'Une a la persona con los proyectos donde está.', 'Sí.'],
  ['Línea punteada', 'Ruta de una persona', 'Aparece al hacer clic en el astronauta.', 'Sí.'],
  ['Línea de vida', 'Tarea en curso', 'Une al astronauta con la luna que está haciendo ahora.', 'Aún no.'],
  ['Estación espacial', 'Equipo o departamento', 'Donde se reúnen cuando no están en un planeta.', 'Aún no.'],
  ['Oxígeno bajo', 'Demasiadas horas', 'El casco avisa para pasar trabajo a otra persona.', 'Aún no.'],
  ['grupo', 'Avisos'],
  ['Cometa', 'Urgencia o fallo crítico', 'La cola mide el tiempo que queda antes de la fecha.', 'Aún no.'],
  ['Asteroide', 'Tarea suelta', 'Espera a que alguien la tome.', 'Aún no.'],
  ['Cinturón de asteroides', 'Pendientes del proyecto', 'Más asteroides, más trabajo sin asignar.', 'Aún no.'],
  ['Asteroide grande', 'Bloqueo grave', 'Amenaza al planeta: un pago, un servidor o una aprobación detenida.', 'Aún no.'],
  ['Agujero negro', 'Cuello de botella', 'Atrapa horas sin avance.', 'Aún no.'],
  ['Agujero de gusano', 'Dependencia entre proyectos', 'El paso se abre cuando termina lo que falta en el otro planeta.', 'Aún no.'],
  ['Bandera', 'Cierre o lanzamiento', 'Se planta en el planeta cuando el proyecto termina.', 'Aún no.'],
  ['Punto rojo', 'Correo sin leer', 'Un punto sobre el planeta.', 'Sí.'],
];

function Simbologia() {
  return (
    <div className="symbol-wrap">
      <table className="symbol-table">
        <caption>Simbología</caption>
        <thead>
          <tr>
            <th scope="col">Símbolo</th>
            <th scope="col">Significa</th>
            <th scope="col">Cómo se lee</th>
            <th scope="col">En el mapa</th>
          </tr>
        </thead>
        <tbody>
          {FILAS.map((fila) => (
            fila[0] === 'grupo' ? (
              <tr key={fila[1]} className="symbol-group">
                <th scope="colgroup" colSpan={4}>{fila[1]}</th>
              </tr>
            ) : (
              <tr key={fila[0]}>
                <th scope="row">{fila[0]}</th>
                <td>{fila[1]}</td>
                <td>{fila[2]}</td>
                <td>{fila[3]}</td>
              </tr>
            )
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Detalle({ onCreate, onOpen }) {
  const { selected, detail, personas, asuntos, setSelected } = useWorkspace();
  if (selected?.kind === 'persona') {
    const person = personas.find((item) => item.id === selected.id);
    if (!person) return <p className="sub">Esa persona ya no está.</p>;
    const suyos = asuntos.filter((item) => item.personas.some((itemPersona) => itemPersona.id === person.id));
    return (
      <>
        <p className="kicker">Astronauta</p>
        <h2>{person.nombre}</h2>
        <p className="sub">En el mapa se apagan los proyectos donde no participa. Entra con el usuario {person.username}</p>
        <p>{frasePersona(person, asuntos)}</p>
        {suyos.length > 0 && (
          <ul className="plain next-list">
            {suyos.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  className="quiet"
                  onClick={() => {
                    setSelected({ kind: 'asunto', id: item.id });
                    onOpen('chat');
                  }}
                >
                  Abrir la conversación de {item.titulo}
                </button>
              </li>
            ))}
          </ul>
        )}
      </>
    );
  }
  if (selected?.kind !== 'asunto') {
    return (
      <>
        <p className="kicker">Empieza aquí</p>
        <h2>Elige un proyecto</h2>
        <p>Haz clic en un planeta. Ahí están la conversación, el correo y los archivos.</p>
        <button type="button" className="primary next" onClick={onCreate}>Nuevo proyecto</button>
      </>
    );
  }
  if (!detail || detail.id !== selected.id) return <p className="sub">Abriendo el proyecto…</p>;
  return (
    <div className="detail-under">
      <div>
      <p className="kicker">{detail.sin_leer ? 'Planeta con correo sin leer' : 'Planeta'}</p>
      <h2>{detail.titulo}</h2>
      <FichaProyecto asunto={detail} nombres={false} />
      <p className="sub">{fraseAsunto(detail)}</p>
      <ul className="legend in-detail">
        {detail.personas.map((persona) => (
          <li key={persona.id}>
            <span className={`pip tone-${persona.tono ?? 'n'}`} aria-hidden="true" />
            {persona.nombre}
          </li>
        ))}
      </ul>
      <div className="next-row">
        <button type="button" className="quiet" onClick={() => onOpen('chat')}>Conversación</button>
        <button type="button" className="quiet" onClick={() => onOpen('correo')}>Correo</button>
        <button type="button" className="quiet" onClick={() => onOpen('archivos')}>Archivos</button>
      </div>
      </div>
      <section>
        <h3>Conversación</h3>
        {detail.mensajes.length === 0 && <p className="sub">Este proyecto todavía no tiene conversación.</p>}
        <ol className="log plain">
          {detail.mensajes.slice(-3).map((mensaje) => (
            <li key={mensaje.id} className="msg">
              <Avatar tono={mensaje.autor.tono} nombre={mensaje.autor.nombre} />
              <div>
                <p className="who">{mensaje.autor.nombre} <time>{cuando(mensaje.creado)}</time></p>
                <p>{mensaje.cuerpo}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
      <section>
        <h3>Correo</h3>
        {detail.correos.length === 0 && <p className="sub">Este proyecto no tiene correo. Escríbelo cuando la decisión tenga que quedar registrada.</p>}
        {detail.correos[0] && (
          <>
            <p className="subject">{detail.correos[0].titulo}</p>
            <p className="meta">De {detail.correos[0].autor.nombre}</p>
            <p>{detail.correos[0].cuerpo}</p>
          </>
        )}
      </section>
      <section>
        <h3>Archivos</h3>
        {detail.archivos.length === 0 && <p className="sub">Este proyecto no tiene archivos. Súbelos cuando haya un documento para compartir.</p>}
        <ul className="plain">
          {detail.archivos.map((archivo) => (
            <li key={archivo.id} className="file-row">
              <a href={archivo.descarga}>{archivo.nombre}</a>
              <span className="meta">{peso(archivo.peso)} · {archivo.autor.nombre}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export function FichaProyecto({ asunto, nombres = true }) {
  if (!asunto) return null;
  const datos = [
    asunto.para_quien ? ['Para quién', asunto.para_quien] : null,
    asunto.resultado ? ['Se quiere lograr', asunto.resultado] : null,
    asunto.para_cuando ? ['Para cuándo', fecha(asunto.para_cuando)] : null,
  ].filter(Boolean);
  const colaboradores = (asunto.personas || []).map((persona) => persona.nombre);
  return (
    <div className="brief">
      {asunto.descripcion ? <p>{asunto.descripcion}</p> : null}
      {(datos.length > 0 || nombres) && (
        <dl>
          {datos.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
          {nombres && (
            <div>
              <dt>Colaboran</dt>
              <dd>{colaboradores.length ? colaboradores.join(', ') : 'Nadie todavía.'}</dd>
            </div>
          )}
        </dl>
      )}
    </div>
  );
}

export function Avatar({ tono, nombre }) {
  const letter = (nombre || '?').slice(0, 1).toUpperCase();
  return <span className={`avatar tone-${tono ?? 'n'}`}>{letter}</span>;
}
