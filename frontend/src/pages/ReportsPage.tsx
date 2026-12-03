import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorState, LoadingState, PageHeader, Panel } from "../components/ui";
import { api } from "../lib/api";
import { chartMetrics, formatMoney, type ChartMetric } from "../lib/money";
import type { Dashboard } from "../lib/types";

export function ReportsPage() {
  const query = useQuery({
    queryKey: ["dashboard", "reports"],
    queryFn: () => api<Dashboard>("/api/v1/financial/dashboard"),
  });
  async function download() {
    const blob = await api<Blob>("/api/v1/financial/reports/summary.csv");
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "financial-summary.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  }
  if (query.isLoading) return <LoadingState />;
  if (query.isError || !query.data)
    return <ErrorState message="Não foi possível consolidar os relatórios." />;
  const data = query.data;
  const byRegion = chartMetrics(data.by_region);
  return (
    <>
      <PageHeader
        title="Relatórios financeiros"
        description="Consolidações auditáveis sem somar naturezas financeiras diferentes."
        actions={
          <button className="button" onClick={() => void download()}>
            <Download /> Exportar resumo CSV
          </button>
        }
      />
      <div className="grid-panels">
        <Panel
          title="Distribuição financeira por região"
          subtitle="Repasses efetivamente pagos"
        >
          <div className="chart-box">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byRegion} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis
                  type="number"
                  tickFormatter={(value) => `${value / 1_000_000} mi`}
                  fontSize={11}
                />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={100}
                  fontSize={11}
                />
                <Tooltip
                  formatter={(_value, _name, item) =>
                    formatMoney((item.payload as ChartMetric).exactValue)
                  }
                />
                <Bar dataKey="value" fill="#1788a8" radius={[0, 5, 5, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
        <Panel title="Premissas do relatório" subtitle="Escopo demonstrativo">
          <div className="grid gap-4 text-sm text-slate-600">
            <p>
              <strong className="text-slate-800">Valor conveniado:</strong> base
              originalmente pactuada.
            </p>
            <p>
              <strong className="text-slate-800">Valor efetivo:</strong> base
              acrescida das emendas de valor.
            </p>
            <p>
              <strong className="text-slate-800">Valor empenhado:</strong>{" "}
              compromisso informado separadamente.
            </p>
            <p>
              <strong className="text-slate-800">Valor repassado:</strong>{" "}
              apenas parcelas com situação paga.
            </p>
          </div>
        </Panel>
      </div>
      <Panel
        title="Municípios com maiores repasses"
        subtitle="Ranking por parcelas pagas"
        className="mt-4"
      >
        <div className="table-wrap" tabIndex={0}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Posição</th>
                <th>Município</th>
                <th>Valor recebido</th>
              </tr>
            </thead>
            <tbody>
              {data.top_municipalities.map((item, index) => (
                <tr key={item.label}>
                  <td>{index + 1}</td>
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
    </>
  );
}
