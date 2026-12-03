import { useQuery } from "@tanstack/react-query";
import {
  BarChart3,
  CircleDollarSign,
  FileWarning,
  HandCoins,
  Landmark,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { chartMetrics, formatMoney, type ChartMetric } from "../lib/money";
import type { Dashboard, Page, FileImport } from "../lib/types";
import {
  ErrorState,
  formatDate,
  LoadingState,
  PageHeader,
  Panel,
  StatusBadge,
} from "../components/ui";

const COLORS = ["#176fa4", "#20a486", "#e3a72d", "#ad4c58", "#667da0"];

export function DashboardPage() {
  const dashboard = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<Dashboard>("/api/v1/financial/dashboard"),
  });
  const imports = useQuery({
    queryKey: ["imports", 0],
    queryFn: () => api<Page<FileImport>>("/api/v1/imports?limit=5"),
  });
  if (dashboard.isLoading)
    return <LoadingState label="Consolidando indicadores" />;
  if (dashboard.isError || !dashboard.data)
    return (
      <ErrorState
        message="Os indicadores financeiros não estão disponíveis."
        retry={() => void dashboard.refetch()}
      />
    );
  const data = dashboard.data;
  const monthlyPaid = chartMetrics(data.monthly_paid);
  const byStatus = chartMetrics(data.by_status);
  const stats = [
    [
      "Municípios",
      data.municipality_count.toLocaleString("pt-BR"),
      "Catálogo oficial IBGE",
      Landmark,
      "",
    ],
    [
      "Convênios",
      data.agreement_count.toLocaleString("pt-BR"),
      `${data.active_agreement_count} ativos`,
      HandCoins,
      "",
    ],
    [
      "Valor efetivo",
      formatMoney(data.effective_amount),
      "Base + aditivos",
      CircleDollarSign,
      "green",
    ],
    [
      "Valor repassado",
      formatMoney(data.paid_amount),
      "Somente parcelas pagas",
      BarChart3,
      "green",
    ],
    [
      "Inconsistências",
      data.invalid_record_count.toLocaleString("pt-BR"),
      `${data.import_count} importações`,
      FileWarning,
      "amber",
    ],
  ] as const;
  return (
    <>
      <PageHeader
        title="Visão executiva"
        description="Acompanhe os principais indicadores financeiros e a qualidade dos dados."
      />
      <div className="stats-grid">
        {stats.map(([label, value, hint, Icon, tone]) => (
          <article className={`stat-card ${tone}`} key={label}>
            <span>{label}</span>
            <strong>{value}</strong>
            <small>{hint}</small>
            <Icon className="absolute right-3 top-3 h-5 w-5 text-slate-300" />
          </article>
        ))}
      </div>
      <div className="charts-grid">
        <Panel
          title="Evolução mensal de repasses"
          subtitle="Parcelas efetivamente pagas por competência"
        >
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyPaid}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#e8edf2"
                />
                <XAxis
                  dataKey="label"
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(value) => `${value / 1_000_000} mi`}
                />
                <Tooltip
                  formatter={(_value, _name, item) =>
                    formatMoney((item.payload as ChartMetric).exactValue)
                  }
                />
                <Bar dataKey="value" fill="#176fa4" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
        <Panel
          title="Distribuição por situação"
          subtitle="Valor conveniado por status"
        >
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={byStatus}
                  dataKey="value"
                  nameKey="label"
                  innerRadius={55}
                  outerRadius={90}
                  paddingAngle={3}
                >
                  {byStatus.map((item, index) => (
                    <Cell
                      key={item.label}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(_value, _name, item) =>
                    formatMoney((item.payload as ChartMetric).exactValue)
                  }
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>
      <div className="grid-panels mt-4">
        <Panel
          title="Maiores valores recebidos"
          subtitle="Municípios por repasses pagos"
        >
          <div className="table-wrap" tabIndex={0}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Município</th>
                  <th>Valor pago</th>
                </tr>
              </thead>
              <tbody>
                {data.top_municipalities.map((item) => (
                  <tr key={item.label}>
                    <td>
                      <span className="table-primary">{item.label}</span>
                    </td>
                    <td>{formatMoney(item.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <Panel
          title="Importações recentes"
          subtitle="Últimos arquivos processados"
        >
          {imports.isLoading ? (
            <LoadingState />
          ) : (
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Arquivo</th>
                    <th>Situação</th>
                    <th>Data</th>
                  </tr>
                </thead>
                <tbody>
                  {imports.data?.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <span className="table-primary">{item.file_name}</span>
                        <span className="table-secondary">
                          {item.valid_records} válidos · {item.invalid_records}{" "}
                          inválidos
                        </span>
                      </td>
                      <td>
                        <StatusBadge status={item.status} />
                      </td>
                      <td>{formatDate(item.created_at, true)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      </div>
    </>
  );
}
