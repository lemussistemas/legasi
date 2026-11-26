import { createContext, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { api } from './api';
import { useAuth } from './auth';

const WorkspaceContext = createContext(null);

export function WorkspaceProvider({ children }) {
  const { setUser } = useAuth();
  const [personas, setPersonas] = useState([]);
  const [asuntos, setAsuntos] = useState([]);
  const [inbox, setInbox] = useState([]);
  const [archivos, setArchivos] = useState([]);
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  const reading = useRef(new Set());

  async function reload() {
    const [people, list, mails, files] = await Promise.all([
      api('/api/auth/personas/'),
      api('/api/asuntos/'),
      api('/api/correos/'),
      api('/api/archivos/'),
    ]);
    setPersonas(people.personas);
    setAsuntos(list);
    setInbox(mails);
    setArchivos(files);
    return list;
  }

  async function abrir(id) {
    const next = await api(`/api/asuntos/${id}/`);
    setDetail(next);
    return next;
  }

  useEffect(() => {
    let alive = true;
    reload()
      .then((list) => {
        if (!alive) return;
        setReady(true);
        if (list[0]) setSelected({ kind: 'asunto', id: list[0].id });
      })
      .catch((err) => {
        if (!alive) return;
        if (err.status === 401) setUser(null);
        else setError(err.message);
        setReady(true);
      });
    return () => {
      alive = false;
    };
  }, [setUser]);

  useEffect(() => {
    if (selected?.kind !== 'asunto') {
      setDetail(null);
      return undefined;
    }
    let alive = true;
    abrir(selected.id).catch((err) => {
      if (alive) setError(err.message);
    });
    return () => {
      alive = false;
    };
  }, [selected]);

  const value = useMemo(() => ({
    personas,
    asuntos,
    inbox,
    archivos,
    selected,
    detail,
    ready,
    error,
    setSelected,
    setError,
    async refresh() {
      setError('');
      try {
        await reload();
        if (selected?.kind === 'asunto') await abrir(selected.id);
      } catch (err) {
        if (err.status === 401) setUser(null);
        else setError(err.message);
      }
    },
    async borrarAsunto(id) {
      await api(`/api/asuntos/${id}/`, { method: 'DELETE' });
      const list = await reload();
      const next = list.find((item) => item.id !== id) || list[0];
      setSelected(next ? { kind: 'asunto', id: next.id } : null);
      if (!next) setDetail(null);
    },
    async crearAsunto(body) {
      const created = await api('/api/asuntos/', { method: 'POST', body });
      setSelected({ kind: 'asunto', id: created.id });
      setDetail(created);
      await reload();
      return created;
    },
    async enviarMensaje(asuntoId, cuerpo) {
      await api(`/api/asuntos/${asuntoId}/mensajes/`, { method: 'POST', body: { cuerpo } });
      await abrir(asuntoId);
      await reload();
    },
    async enviarCorreo(asuntoId, payload) {
      await api(`/api/asuntos/${asuntoId}/correos/`, { method: 'POST', body: payload });
      await abrir(asuntoId);
      await reload();
    },
    async subirArchivo(asuntoId, file) {
      const form = new FormData();
      form.append('archivo', file);
      await api(`/api/asuntos/${asuntoId}/archivos/`, { method: 'POST', form });
      await abrir(asuntoId);
      await reload();
    },
    async invitar(payload) {
      const result = await api('/api/auth/invitar/', { method: 'POST', body: payload });
      await reload();
      return result;
    },
    async marcarLeido(correoId) {
      if (reading.current.has(correoId)) return;
      reading.current.add(correoId);
      try {
        const result = await api(`/api/correos/${correoId}/leido/`, { method: 'POST', body: {} });
        setInbox((current) => current.map((item) => (item.id === correoId ? { ...item, leido: true } : item)));
        setAsuntos((current) => current.map((item) => (
          item.id === result.asunto ? { ...item, sin_leer: result.sin_leer } : item
        )));
        setDetail((current) => {
          if (!current || current.id !== result.asunto) return current;
          return {
            ...current,
            sin_leer: result.sin_leer,
            correos: current.correos.map((item) => (item.id === correoId ? { ...item, leido: true } : item)),
          };
        });
      } catch {
        reading.current.delete(correoId);
      }
    },
  }), [personas, asuntos, inbox, archivos, selected, detail, ready, error, setUser]);

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() {
  return useContext(WorkspaceContext);
}
