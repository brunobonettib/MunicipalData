import { useQuery } from "@tanstack/react-query";
import { useAuth } from "../auth/AuthProvider";
import { formatDate, PageHeader, Panel, StatusBadge } from "../components/ui";
import { api } from "../lib/api";

interface Ready {
  status: string;
  database: string;
}

export function SettingsPage() {
  const { user, logout } = useAuth();
  const readiness = useQuery({
    queryKey: ["readiness"],
    queryFn: () => api<Ready>("/ready"),
    refetchInterval: 30_000,
  });
  return (
    <>
      <PageHeader
        title="Configurações"
        description="Informações da sessão, segurança e disponibilidade do ambiente."
      />
      <div className="grid-panels">
        <Panel title="Minha sessão">
          <div className="settings-list">
            <div className="settings-row">
              <div>
                <strong>{user?.full_name}</strong>
                <span className="block">{user?.email}</span>
              </div>
              <StatusBadge status="active" />
            </div>
            <div className="settings-row">
              <div>
                <strong>Perfil de acesso</strong>
                <span className="block">Permissões aplicadas pelo backend</span>
              </div>
              <span>{user?.role.name}</span>
            </div>
            <div className="settings-row">
              <div>
                <strong>Último login</strong>
                <span className="block">
                  Horário registrado na autenticação
                </span>
              </div>
              <span>{formatDate(user?.last_login_at, true)}</span>
            </div>
            <button className="button danger" onClick={() => void logout()}>
              Encerrar sessão e revogar token
            </button>
          </div>
        </Panel>
        <Panel title="Disponibilidade">
          <div className="settings-list">
            <div className="settings-row">
              <div>
                <strong>API MunicipalData</strong>
                <span className="block">
                  Verificação atualizada a cada 30 segundos
                </span>
              </div>
              <StatusBadge
                status={
                  readiness.data?.status === "ready" ? "active" : "failed"
                }
              />
            </div>
            <div className="settings-row">
              <strong>PostgreSQL</strong>
              <span>{readiness.data?.database ?? "Verificando"}</span>
            </div>
            <div className="settings-row">
              <div>
                <strong>Classificação de dados</strong>
                <span className="block">
                  Financeiros demonstrativos; municípios de fonte pública
                </span>
              </div>
              <span>Sintético / público</span>
            </div>
          </div>
        </Panel>
      </div>
    </>
  );
}
