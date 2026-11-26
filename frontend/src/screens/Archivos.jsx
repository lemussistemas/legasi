import { useState } from 'react';
import { peso } from '../format';
import { useWorkspace } from '../workspace';

export function Archivos() {
  const { archivos, asuntos, selected, setSelected, subirArchivo } = useWorkspace();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const asuntoId = selected?.kind === 'asunto' ? selected.id : asuntos[0]?.id;

  async function onFile(event) {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !asuntoId) return;
    setPending(true);
    setError('');
    try {
      if (selected?.kind !== 'asunto') setSelected({ kind: 'asunto', id: asuntoId });
      await subirArchivo(asuntoId, file);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  const groups = asuntos
    .map((asunto) => ({ asunto, files: archivos.filter((file) => file.asunto.id === asunto.id) }))
    .filter((group) => group.files.length);

  return (
    <div className="column">
      <div className="upload-row">
        <label className="quiet upload">
          {pending ? 'Subiendo…' : 'Subir archivo'}
          <input
            type="file"
            hidden
            disabled={!asuntoId || pending}
            accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.doc,.docx,.xls,.xlsx,.pptx"
            onChange={onFile}
          />
        </label>
        <p className="hint">
          {asuntoId
            ? `Queda en ${asuntos.find((item) => item.id === asuntoId)?.titulo || 'el proyecto'}. PDF, Office, imagen o texto, hasta 15 MB.`
            : 'Crea un proyecto antes de subir un documento.'}
        </p>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {groups.length === 0 && <p className="sub">Todavía no hay archivos. Súbelos cuando haya un documento para compartir.</p>}
      {groups.map((group) => (
        <section key={group.asunto.id} className="files-block">
          <button
            type="button"
            className="group"
            aria-pressed={asuntoId === group.asunto.id}
            onClick={() => setSelected({ kind: 'asunto', id: group.asunto.id })}
          >
            {group.asunto.titulo}
          </button>
          <ul className="plain">
            {group.files.map((file) => (
              <li key={file.id} className="file-row">
                <a href={file.descarga}>{file.nombre}</a>
                <span className="meta">{peso(file.peso)} · {file.autor.nombre}</span>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
