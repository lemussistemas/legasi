import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from './auth';
import { Activar } from './screens/Activar';
import { Entrar } from './screens/Entrar';
import { Espacio } from './screens/Espacio';

function Private({ children }) {
  const { user } = useAuth();
  const location = useLocation();
  if (user === undefined) return <p className="pending">Abriendo el espacio…</p>;
  if (!user) return <Navigate to="/entrar" replace state={{ from: location }} />;
  return children;
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/entrar" element={<Entrar />} />
        <Route path="/activar" element={<Activar />} />
        <Route path="/*" element={<Private><Espacio /></Private>} />
      </Routes>
    </BrowserRouter>
  );
}
