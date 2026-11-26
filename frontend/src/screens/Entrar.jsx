import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../auth';

export function Entrar() {
  const { user, login, confirmarCodigo, configurar } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [codigo, setCodigo] = useState('');
  const [paso, setPaso] = useState('clave');
  const [qr, setQr] = useState('');
  const [secreto, setSecreto] = useState('');
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);

  if (user) return <Navigate to="/" replace />;
  if (user === undefined) return <p className="pending">Abriendo el espacio…</p>;

  async function onClave(event) {
    event.preventDefault();
    setPending(true);
    setError('');
    try {
      const result = await login(username.trim().toLowerCase(), password);
      if (result.paso === 'configurar') {
        setQr(result.qr);
        setSecreto(result.secreto);
        setPaso('configurar');
      } else {
        setPaso('codigo');
      }
      setCodigo('');
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  async function onCodigo(event) {
    event.preventDefault();
    setPending(true);
    setError('');
    try {
      if (paso === 'configurar') await configurar(codigo);
      else await confirmarCodigo(codigo);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="gate">
      <div className="gate-art" aria-hidden="true">
        <svg viewBox="0 0 320 360" className="mark">
          <line x1="70" y1="78" x2="250" y2="70" />
          <line x1="70" y1="78" x2="160" y2="286" />
          <line x1="250" y1="70" x2="160" y2="286" />
          <line x1="70" y1="78" x2="168" y2="168" />
          <line x1="250" y1="70" x2="168" y2="168" />
          <line x1="160" y1="286" x2="168" y2="168" />
          <line x1="118" y1="150" x2="214" y2="188" />
          <circle className="ring a" cx="70" cy="78" r="16" />
          <circle className="ring b" cx="250" cy="70" r="16" />
          <circle className="ring c" cx="160" cy="286" r="16" />
          <circle className="ring b" cx="118" cy="150" r="11" />
          <circle className="ring c" cx="214" cy="188" r="11" />
          <circle className="shared" cx="168" cy="168" r="10" />
          <circle className="core" cx="168" cy="168" r="2.2" />
        </svg>
      </div>
      {paso === 'clave' ? (
        <form className="gate-form" onSubmit={onClave}>
          <p className="kicker">Paso 1 de 2</p>
          <h1 className="wordmark">Proyectos</h1>
          <p className="lead">Escribe el usuario que te asignaron y tu contraseña. En el siguiente paso va el código del teléfono.</p>
          <label className="field">
            <span>Usuario</span>
            <input
              autoComplete="username"
              autoCapitalize="none"
              spellCheck="false"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
            />
          </label>
          <label className="field">
            <span>Contraseña</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="primary" type="submit" disabled={pending}>
            {pending ? 'Comprobando…' : 'Continuar'}
          </button>
          <p className="hint">El acceso es por invitación. La sesión se cierra sola tras doce horas sin uso.</p>
        </form>
      ) : (
        <form className="gate-form" onSubmit={onCodigo}>
          <p className="kicker">Paso 2 de 2</p>
          <h1 className="wordmark">{paso === 'configurar' ? 'Conecta el teléfono' : 'Código del teléfono'}</h1>
          {paso === 'configurar' ? (
            <>
              <p className="lead">Solo esta vez: abre Google Authenticator o Microsoft Authenticator, escanea el cuadro y escribe los seis números.</p>
              <div className="qr-wrap">
                <img className="qr" src={qr} alt="Código QR del autenticador" />
                <p className="hint">Si no puedes escanear, escribe esta clave en la aplicación.</p>
                <p className="secret">{secreto}</p>
              </div>
            </>
          ) : (
            <p className="lead">Abre la aplicación del teléfono y copia los seis números de tu cuenta. Cambian cada medio minuto.</p>
          )}
          <label className="field">
            <span>Código</span>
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
          {error && <p className="error" role="alert">{error}</p>}
          <button className="primary" type="submit" disabled={pending || codigo.length !== 6}>
            {pending ? 'Comprobando…' : 'Entrar'}
          </button>
          <button
            className="quiet"
            type="button"
            onClick={() => {
              setPaso('clave');
              setError('');
              setCodigo('');
            }}
          >
            Volver
          </button>
        </form>
      )}
    </main>
  );
}
