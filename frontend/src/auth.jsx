import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { api, ensureCsrf } from './api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    let alive = true;
    ensureCsrf()
      .catch(() => {})
      .finally(() => {
        api('/api/auth/yo/')
          .then((me) => {
            if (alive) setUser(me);
          })
          .catch(() => {
            if (alive) setUser(null);
          });
      });
    return () => {
      alive = false;
    };
  }, []);

  const value = useMemo(
    () => ({
      user,
      async login(username, password) {
        await ensureCsrf();
        return api('/api/auth/entrar/', { method: 'POST', body: { username, password } });
      },
      async confirmarCodigo(codigo) {
        await ensureCsrf();
        const me = await api('/api/auth/codigo/', { method: 'POST', body: { codigo } });
        setUser(me);
        return me;
      },
      async configurar(codigo) {
        await ensureCsrf();
        const me = await api('/api/auth/configurar/', { method: 'POST', body: { codigo } });
        setUser(me);
        return me;
      },
      async logout() {
        await api('/api/auth/salir/', { method: 'POST', body: {} });
        setUser(null);
      },
      setUser,
    }),
    [user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
