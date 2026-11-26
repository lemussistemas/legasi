import { useEffect, useRef, useState } from 'react';
import { api } from '../api';

const TITULOS = {
  mensaje: (aviso) => `Conversación en ${aviso.proyecto}`,
  correo: (aviso) => `Correo en ${aviso.proyecto}`,
  archivo: (aviso) => `Archivo en ${aviso.proyecto}`,
  proyecto: () => 'Proyecto nuevo',
};

function mostrar(aviso) {
  const note = new Notification(TITULOS[aviso.tipo]?.(aviso) || 'Proyectos', {
    body: aviso.texto,
    tag: aviso.id,
  });
  note.onclick = () => {
    window.focus();
    note.close();
  };
}

export function Avisos() {
  const vistos = useRef(null);
  const [permiso, setPermiso] = useState(() => (
    typeof Notification === 'undefined' ? 'unsupported' : Notification.permission
  ));

  useEffect(() => {
    if (permiso === 'unsupported') return undefined;
    let alive = true;

    async function mirar() {
      try {
        const data = await api('/api/avisos/');
        if (!alive) return;
        const lista = data.avisos || [];
        if (vistos.current === null) {
          vistos.current = new Set(lista.map((aviso) => aviso.id));
          return;
        }
        const nuevos = lista.filter((aviso) => !vistos.current.has(aviso.id));
        lista.forEach((aviso) => vistos.current.add(aviso.id));
        if (permiso === 'granted') nuevos.slice(0, 3).forEach(mostrar);
      } catch {
        // La sesión sigue abierta. El siguiente vistazo lo reintenta.
      }
    }

    mirar();
    const timer = setInterval(mirar, 20000);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [permiso]);

  if (permiso === 'unsupported') return null;

  async function activar() {
    const next = await Notification.requestPermission();
    setPermiso(next);
  }

  if (permiso === 'granted') {
    return <span className="chip">Avisos activos</span>;
  }

  return (
    <button type="button" className="quiet" onClick={activar} disabled={permiso === 'denied'}>
      {permiso === 'denied' ? 'Avisos bloqueados' : 'Activar avisos'}
    </button>
  );
}
