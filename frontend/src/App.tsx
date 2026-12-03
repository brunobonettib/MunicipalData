import { lazy, Suspense } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth/AuthProvider";
import { AppLayout } from "./components/AppLayout";
import { LoadingState } from "./components/ui";
import { LoginPage } from "./pages/LoginPage";

const DashboardPage = lazy(() =>
  import("./pages/DashboardPage").then((module) => ({
    default: module.DashboardPage,
  })),
);
const MunicipalitiesPage = lazy(() =>
  import("./pages/MunicipalitiesPage").then((module) => ({
    default: module.MunicipalitiesPage,
  })),
);
const MunicipalityDetailPage = lazy(() =>
  import("./pages/MunicipalitiesPage").then((module) => ({
    default: module.MunicipalityDetailPage,
  })),
);
const AgenciesPage = lazy(() =>
  import("./pages/AgenciesPage").then((module) => ({
    default: module.AgenciesPage,
  })),
);
const AgreementsPage = lazy(() =>
  import("./pages/AgreementsPage").then((module) => ({
    default: module.AgreementsPage,
  })),
);
const AgreementDetailPage = lazy(() =>
  import("./pages/AgreementsPage").then((module) => ({
    default: module.AgreementDetailPage,
  })),
);
const TransfersPage = lazy(() =>
  import("./pages/TransfersPage").then((module) => ({
    default: module.TransfersPage,
  })),
);
const AmendmentsPage = lazy(() =>
  import("./pages/AmendmentsPage").then((module) => ({
    default: module.AmendmentsPage,
  })),
);
const ImportsPage = lazy(() =>
  import("./pages/ImportsPage").then((module) => ({
    default: module.ImportsPage,
  })),
);
const ImportDetailPage = lazy(() =>
  import("./pages/ImportsPage").then((module) => ({
    default: module.ImportDetailPage,
  })),
);
const ReportsPage = lazy(() =>
  import("./pages/ReportsPage").then((module) => ({
    default: module.ReportsPage,
  })),
);
const UsersPage = lazy(() =>
  import("./pages/UsersPage").then((module) => ({ default: module.UsersPage })),
);
const AuditPage = lazy(() =>
  import("./pages/AuditPage").then((module) => ({ default: module.AuditPage })),
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((module) => ({
    default: module.SettingsPage,
  })),
);

function ProtectedRoute() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <LoadingState label="Validando sessão" />;
  return user ? (
    <AppLayout />
  ) : (
    <Navigate to="/login" state={{ from: location.pathname }} replace />
  );
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  return user?.role.code === "ADMIN" ? children : <Navigate to="/" replace />;
}

function NotFoundPage() {
  return (
    <div className="state-box">
      <div className="state-icon">404</div>
      <h1>Página não encontrada</h1>
      <p>O endereço informado não pertence ao MunicipalData.</p>
      <a className="button" href="/">
        Voltar ao início
      </a>
    </div>
  );
}

export default function App() {
  return (
    <Suspense fallback={<LoadingState label="Carregando módulo" />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<ProtectedRoute />}>
          <Route index element={<DashboardPage />} />
          <Route path="municipios" element={<MunicipalitiesPage />} />
          <Route
            path="municipios/:ibgeCode"
            element={<MunicipalityDetailPage />}
          />
          <Route path="orgaos" element={<AgenciesPage />} />
          <Route path="convenios" element={<AgreementsPage />} />
          <Route
            path="convenios/:agreementId"
            element={<AgreementDetailPage />}
          />
          <Route path="repasses" element={<TransfersPage />} />
          <Route path="emendas" element={<AmendmentsPage />} />
          <Route path="importacoes" element={<ImportsPage />} />
          <Route path="importacoes/:importId" element={<ImportDetailPage />} />
          <Route
            path="importacoes/:importId/inconsistencias"
            element={<ImportDetailPage issuesOnly />}
          />
          <Route path="relatorios" element={<ReportsPage />} />
          <Route
            path="usuarios"
            element={
              <AdminRoute>
                <UsersPage />
              </AdminRoute>
            }
          />
          <Route
            path="auditoria"
            element={
              <AdminRoute>
                <AuditPage />
              </AdminRoute>
            }
          />
          <Route path="configuracoes" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  );
}
