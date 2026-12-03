import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FileCheck2, FileUp, UploadCloud } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthProvider";
import {
  EmptyState,
  ErrorState,
  Feedback,
  formatDate,
  LoadingState,
  PageHeader,
  Pagination,
  Panel,
  StatusBadge,
} from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { FileImport, ImportPreview, Page } from "../lib/types";

export function ImportsPage() {
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [feedback, setFeedback] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const query = useQuery({
    queryKey: ["imports", offset],
    queryFn: () =>
      api<Page<FileImport>>(`/api/v1/imports?offset=${offset}&limit=20`),
  });
  const upload = useMutation({
    mutationFn: (file: File) => {
      const body = new FormData();
      body.append("file", file);
      return api<FileImport>("/api/v1/imports", { method: "POST", body });
    },
    onSuccess: (result) => {
      setFeedback({
        type: "success",
        text: result.idempotent_replay
          ? "Arquivo já processado: o resultado existente foi reutilizado."
          : "Arquivo processado e registrado com sucesso.",
      });
      void queryClient.invalidateQueries({ queryKey: ["imports"] });
    },
    onError: (reason) =>
      setFeedback({
        type: "error",
        text:
          reason instanceof ApiError
            ? reason.message
            : "Falha ao processar arquivo.",
      }),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFeedback(null);
    const file = new FormData(event.currentTarget).get("file");
    if (file instanceof File && file.size) upload.mutate(file);
  }
  return (
    <>
      <PageHeader
        title="Importação de planilhas"
        description="Processe CSV ou XLSX com validação, deduplicação e relatório rastreável."
      />
      <div className="grid-panels">
        <Panel
          title="Enviar novo arquivo"
          subtitle="Limite configurado pelo backend; macros e fórmulas não são executadas"
        >
          {canWrite ? (
            <form onSubmit={submit}>
              {feedback && (
                <Feedback type={feedback.type}>{feedback.text}</Feedback>
              )}
              <label className="dropzone">
                <div>
                  <UploadCloud />
                  <strong className="block text-slate-700">
                    Selecione uma planilha
                  </strong>
                  <p className="my-2 text-sm">
                    CSV ou XLSX com o layout de convênios
                  </p>
                  <input name="file" type="file" accept=".csv,.xlsx" required />
                </div>
              </label>
              <div className="form-actions">
                <button className="button" disabled={upload.isPending}>
                  <FileUp />{" "}
                  {upload.isPending ? "Processando..." : "Processar arquivo"}
                </button>
              </div>
            </form>
          ) : (
            <EmptyState
              title="Acesso somente leitura"
              description="Seu perfil pode consultar o histórico, mas não enviar arquivos."
            />
          )}
        </Panel>
        <Panel
          title="Como funciona"
          subtitle="Estratégia de importação parcial e segura"
        >
          <ol className="grid gap-4 text-sm text-slate-600">
            <li>
              <strong className="text-slate-800">1. Validação segura</strong>
              <br />
              Extensão, conteúdo, tamanho e layout são verificados em memória.
            </li>
            <li>
              <strong className="text-slate-800">
                2. Classificação por linha
              </strong>
              <br />
              Registros válidos ficam em staging; inválidos e duplicados recebem
              diagnóstico.
            </li>
            <li>
              <strong className="text-slate-800">3. Promoção controlada</strong>
              <br />
              Linhas aceitas podem gerar convênios de forma transacional e
              idempotente.
            </li>
          </ol>
        </Panel>
      </div>
      <Panel
        title="Histórico de importações"
        subtitle="Arquivos identificados por hash SHA-256"
        className="mt-4"
      >
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar o histórico." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhuma importação"
            description="Envie o primeiro arquivo demonstrativo."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Arquivo</th>
                    <th>Processamento</th>
                    <th>Válidos</th>
                    <th>Inválidos</th>
                    <th>Duplicados</th>
                    <th>Data</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/importacoes/${item.id}`}>
                          {item.file_name}
                        </Link>
                        <span className="table-secondary">
                          {(item.file_size / 1024).toFixed(1)} KB
                        </span>
                      </td>
                      <td>
                        <StatusBadge status={item.status} />
                      </td>
                      <td>{item.valid_records}</td>
                      <td>{item.invalid_records}</td>
                      <td>{item.duplicate_records}</td>
                      <td>{formatDate(item.created_at, true)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              offset={offset}
              limit={20}
              total={query.data.total}
              onChange={setOffset}
            />
          </>
        )}
      </Panel>
    </>
  );
}

export function ImportDetailPage({
  issuesOnly = false,
}: {
  issuesOnly?: boolean;
}) {
  const { importId = "" } = useParams();
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const queryClient = useQueryClient();
  const [message, setMessage] = useState("");
  const detail = useQuery({
    queryKey: ["import", importId],
    queryFn: () => api<FileImport>(`/api/v1/imports/${importId}`),
  });
  const preview = useQuery({
    queryKey: ["import-preview", importId],
    queryFn: () =>
      api<ImportPreview>(
        `/api/v1/imports/${importId}/preview?row_limit=100&issue_limit=100`,
      ),
  });
  const promote = useMutation({
    mutationFn: () =>
      api<{ created_agreements: number; existing_agreements: number }>(
        `/api/v1/imports/${importId}/promote`,
        { method: "POST" },
      ),
    onSuccess: (result) => {
      setMessage(
        `${result.created_agreements} convênio(s) criado(s); ${result.existing_agreements} já existiam.`,
      );
      void queryClient.invalidateQueries({ queryKey: ["agreements"] });
    },
    onError: (reason) =>
      setMessage(
        reason instanceof ApiError ? reason.message : "Falha na promoção.",
      ),
  });
  async function download() {
    const blob = await api<Blob>(`/api/v1/imports/${importId}/report`);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `import-${importId}-issues.csv`;
    anchor.click();
    URL.revokeObjectURL(url);
  }
  if (detail.isLoading || preview.isLoading) return <LoadingState />;
  if (detail.isError || !detail.data || preview.isError || !preview.data)
    return <ErrorState message="Importação não localizada." />;
  const item = detail.data;
  const data = preview.data;
  return (
    <>
      <PageHeader
        title={issuesOnly ? "Relatório de inconsistências" : item.file_name}
        description={`Processado em ${formatDate(item.processed_at, true)}`}
        actions={
          <>
            <button
              className="button secondary"
              onClick={() => void download()}
            >
              <Download /> Baixar CSV
            </button>
            {canWrite && !issuesOnly && item.status !== "failed" && (
              <button
                className="button"
                disabled={promote.isPending}
                onClick={() => promote.mutate()}
              >
                <FileCheck2 />{" "}
                {promote.isPending ? "Promovendo..." : "Promover válidos"}
              </button>
            )}
          </>
        }
      />
      {message && (
        <Feedback type={message.includes("Falha") ? "error" : "success"}>
          {message}
        </Feedback>
      )}
      <div className="stats-grid">
        <article className="stat-card">
          <span>Total</span>
          <strong>{item.total_records}</strong>
        </article>
        <article className="stat-card green">
          <span>Válidos</span>
          <strong>{item.valid_records}</strong>
        </article>
        <article className="stat-card amber">
          <span>Inválidos</span>
          <strong>{item.invalid_records}</strong>
        </article>
        <article className="stat-card amber">
          <span>Duplicados</span>
          <strong>{item.duplicate_records}</strong>
        </article>
        <article className="stat-card">
          <span>Situação</span>
          <strong className="text-base">
            <StatusBadge status={item.status} />
          </strong>
        </article>
      </div>
      {!issuesOnly && (
        <Panel
          title="Pré-visualização dos registros válidos"
          subtitle="Dados normalizados antes da promoção"
        >
          <div className="table-wrap" tabIndex={0}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Linha</th>
                  <th>Convênio</th>
                  <th>Município</th>
                  <th>Órgão</th>
                  <th>Valor</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((row) => (
                  <tr key={row.source_row}>
                    <td>{row.source_row}</td>
                    <td>{String(row.payload.agreement_number ?? "—")}</td>
                    <td>{String(row.payload.municipality_name ?? "—")}</td>
                    <td>{String(row.payload.agency ?? "—")}</td>
                    <td>{String(row.payload.total_amount ?? "—")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
      <Panel
        title="Inconsistências identificadas"
        subtitle="Campo, código e diagnóstico por linha"
        className="mt-4"
      >
        {!data.issues.length ? (
          <EmptyState
            title="Sem inconsistências"
            description="Todas as linhas foram aceitas."
          />
        ) : (
          <div className="table-wrap" tabIndex={0}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Linha</th>
                  <th>Campo</th>
                  <th>Código</th>
                  <th>Descrição</th>
                </tr>
              </thead>
              <tbody>
                {data.issues.map((issue, index) => (
                  <tr key={`${issue.row_number}-${issue.code}-${index}`}>
                    <td>{issue.row_number ?? "Arquivo"}</td>
                    <td>{issue.field ?? "—"}</td>
                    <td>{issue.code}</td>
                    <td>{issue.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </>
  );
}
