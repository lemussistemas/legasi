import { useEffect, useState } from 'react';
import { Link, Navigate, useSearchParams } from 'react-router-dom';
import { api, ensureCsrf } from '../api';
import { useAuth } from '../auth';

const USUARIO = /^[a-z][a-z0-9._-]{1,31}$/;

export function Activar() {
  const { user, setUser } = useAuth();
  const [params] = useSearchParams();
  const token = params.get('token') || '';
  const [info, setInfo] = useState(null);
  const [username, setUsername] = useState('');
  const [qr, setQr] = useState(null);
  const [password, setPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [codigo, setCodigo] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (!token) return undefined;
    let alive = true;
    api(`/api/auth/activar/?token=${encodeURIComponent(token)}`)
      .then((data) => {
        if (alive) setInfo(data);
      })
      .catch((err) => {
        if (alive) setError(err.message);
      });
    return () => {
      alive = false;
    };
  }, [token]);

  useEffect(() => {
    const elegido = username.trim().toLowerCase();
    if (!token || !info || !USUARIO.test(elegido)) {
      setQr(null);
      return undefined;
    }
    let alive = true;
    const timer = setTimeout(() => {
      ensureCsrf()
        .then(() => api('/api/auth/activar/usuario/', {
          method: 'POST',
          body: { token, username: elegido },
        }))
        .then((data) => {
          if (!alive) return;
          setQr(data);
          setError('');
        })
        .catch((err) => {
          if (!alive) return;
          setQr(null);
          const extra = err.body?.username;
          setError(Array.isArray(extra) ? extra[0] : err.message);
        });
    }, 400);
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [token, info, username]);

  if (user === undefined) return <p className="pending">Abriendo el espacio…</p>;
  if (user) return <Navigate to="/" replace />;

  async function onSubmit(event) {
    event.preventDefault();
    if (password !== repeat) {
      setError('Las contraseñas no coinciden.');
      return;
    }
    setPending(true);
    setError('');
    try {
      await ensureCsrf();
      const me = await api('/api/auth/activar/', {
        method: 'POST',
        body: { token, username: username.trim().toLowerCase(), password, codigo },
      });
      setUser(me);
    } catch (err) {
      const extra = err.body?.password;
      setError(Array.isArray(extra) ? extra[0] : err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="gate gate-single gate-enroll">
      <form className="gate-form" onSubmit={onSubmit}>
        <h1 className="wordmark">Tu acceso</h1>
        <p className="lead">
          {info
            ? `${info.nombre}, elige tu usuario y tu contraseña. El código del autenticador aparece aquí mismo.`
            : 'El enlace caduca en 24 horas y solo funciona una vez.'}
        </p>
        {!token && <p className="error" role="alert">Este enlace no trae invitación. Pide otra.</p>}
        {info && (
          <label className="field">
            <span>Usuario</span>
            <input
              autoCapitalize="none"
              autoComplete="username"
              spellCheck="false"
              maxLength={32}
              value={username}
              onChange={(event) => setUsername(event.target.value.toLowerCase())}
              required
            />
          </label>
        )}
        {qr && (
          <div className="qr-wrap">
            <img className="qr" src={qr.qr} alt="Código QR del autenticador" />
            <p className="hint">Escanéalo con la aplicación autenticadora. Si no puedes, usa esta clave. Si cambias el usuario, vuelve a escanear.</p>
            <p className="secret">{qr.secreto}</p>
          </div>
        )}
        <label className="field">
          <span>Contraseña</span>
          <input
            type="password"
            autoComplete="new-password"
            minLength={12}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </label>
        <label className="field">
          <span>Repite la contraseña</span>
          <input
            type="password"
            autoComplete="new-password"
            minLength={12}
            value={repeat}
            onChange={(event) => setRepeat(event.target.value)}
            required
          />
        </label>
        <label className="field">
          <span>Código del autenticador</span>
          <input
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9]{6}"
            maxLength={6}
            value={codigo}
            onChange={(event) => setCodigo(event.target.value.replace(/\D/g, '').slice(0, 6))}
            required
          />
        </label>
        <p className="hint">La contraseña lleva mínimo 12 caracteres. El código son los seis dígitos del teléfono.</p>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" type="submit" disabled={pending || !token || !qr || codigo.length !== 6}>
          {pending ? 'Activando…' : 'Activar acceso'}
        </button>
        <Link className="text-link" to="/entrar">Ya tengo acceso</Link>
      </form>
    </main>
  );
}
