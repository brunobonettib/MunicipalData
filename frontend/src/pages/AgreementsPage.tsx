import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthProvider";
import {
  EmptyState,
  ErrorState,
  Feedback,
  formatDate,
  formatMoney,
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  Panel,
  StatusBadge,
} from "../components/ui";
import { api, ApiError, queryString } from "../lib/api";
import type {
  Agency,
  Agreement,
  Amendment,
  Page,
  Transfer,
} from "../lib/types";

const statusOptions = [
  ["PLANNED", "Planejado"],
  ["ACTIVE", "Ativo"],
  ["COMPLETED", "Concluído"],
  ["SUSPENDED", "Suspenso"],
  ["CANCELLED", "Cancelado"],
];

export function AgreementsPage() {
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Agreement | null>(null);
  const [error, setError] = useState("");
  const query = useQuery({
    queryKey: ["agreements", offset, search, statusFilter],
    queryFn: () =>
      api<Page<Agreement>>(
        `/api/v1/agreements${queryString({ offset, limit: 20, search, agreement_status: statusFilter })}`,
      ),
  });
  const agencies = useQuery({
    queryKey: ["agencies", "all"],
    queryFn: () => api<Page<Agency>>("/api/v1/agencies?limit=100&active=true"),
  });
  const create = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Agreement>("/api/v1/agreements", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setOpen(false);
      void queryClient.invalidateQueries({ queryKey: ["agreements"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao cadastrar convênio.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const data = new FormData(event.currentTarget);
    create.mutate({
      municipality_ibge_code: data.get("municipality"),
      agency_id: data.get("agency"),
      agreement_number: data.get("number"),
      description: data.get("description"),
      status: data.get("status"),
      planned_amount: data.get("planned") || null,
      agreed_amount: data.get("agreed"),
      committed_amount: data.get("committed") || "0.00",
      start_date: data.get("start"),
      end_date: data.get("end"),
    });
  }
  return (
    <>
      <PageHeader
        title="Convênios"
        description="Gerencie instrumentos, vigência e valores sem misturar naturezas financeiras."
        actions={
          canWrite ? (
            <Modal
              open={open}
              onOpenChange={setOpen}
              title="Novo convênio"
              description="Todos os dados financeiros criados aqui são demonstrativos."
              trigger={
                <button className="button">
                  <Plus /> Novo convênio
                </button>
              }
            >
              <form onSubmit={submit}>
                {error && <Feedback type="error">{error}</Feedback>}
                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="agreement-number">Número</label>
                    <input
                      id="agreement-number"
                      className="input"
                      name="number"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-status">Situação</label>
                    <select
                      id="agreement-status"
                      className="select"
                      name="status"
                      defaultValue="ACTIVE"
                    >
                      {statusOptions.map(([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-municipality">Código IBGE</label>
                    <input
                      id="agreement-municipality"
                      className="input"
                      name="municipality"
                      pattern="42[0-9]{5}"
                      required
                      placeholder="4205407"
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-agency">Órgão</label>
                    <select
                      id="agreement-agency"
                      className="select"
                      name="agency"
                      required
                    >
                      <option value="">Selecione</option>
                      {agencies.data?.items.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-planned">Valor previsto</label>
                    <input
                      id="agreement-planned"
                      className="input"
                      name="planned"
                      type="number"
                      min="0"
                      step="0.01"
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-agreed">Valor conveniado</label>
                    <input
                      id="agreement-agreed"
                      className="input"
                      name="agreed"
                      type="number"
                      min="0"
                      step="0.01"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-committed">Valor empenhado</label>
                    <input
                      id="agreement-committed"
                      className="input"
                      name="committed"
                      type="number"
                      min="0"
                      step="0.01"
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-start">Início</label>
                    <input
                      id="agreement-start"
                      className="input"
                      name="start"
                      type="date"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agreement-end">Fim</label>
                    <input
                      id="agreement-end"
                      className="input"
                      name="end"
                      type="date"
                      required
                    />
                  </div>
                  <div className="field wide">
                    <label htmlFor="agreement-description">Objeto</label>
                    <textarea
                      id="agreement-description"
                      className="textarea"
                      name="description"
                      required
                    />
                  </div>
                </div>
                <div className="form-actions">
                  <button className="button" disabled={create.isPending}>
                    {create.isPending ? "Salvando..." : "Cadastrar convênio"}
                  </button>
                </div>
              </form>
            </Modal>
          ) : undefined
        }
      />
      {editing && (
        <AgreementEditModal
          agreement={editing}
          onClose={() => setEditing(null)}
        />
      )}
      <Panel>
        <div className="filters">
          <div className="field flex-1">
            <label htmlFor="agreement-search">Pesquisar</label>
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                id="agreement-search"
                className="input pl-9"
                placeholder="Número ou objeto"
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setOffset(0);
                }}
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="agreement-filter-status">Situação</label>
            <select
              id="agreement-filter-status"
              className="select"
              value={statusFilter}
              onChange={(event) => {
                setStatusFilter(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">Todas</option>
              {statusOptions.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        </div>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar os convênios." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum convênio encontrado"
            description="Cadastre um registro ou ajuste os filtros."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Convênio</th>
                    <th>Município</th>
                    <th>Órgão</th>
                    <th>Situação</th>
                    <th>Valor efetivo</th>
                    <th>Repassado</th>
                    {canWrite && <th>Ações</th>}
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/convenios/${item.id}`}>
                          {item.agreement_number}
                        </Link>
                        <span className="table-secondary">
                          {item.description.slice(0, 54)}
                          {item.description.length > 54 ? "…" : ""}
                        </span>
                      </td>
                      <td>{item.municipality_name}</td>
                      <td>{item.agency_name}</td>
                      <td>
                        <StatusBadge status={item.status} />
                      </td>
                      <td>{formatMoney(item.effective_amount)}</td>
                      <td>{formatMoney(item.paid_amount)}</td>
                      {canWrite && (
                        <td>
                          <button
                            className="button secondary small"
                            onClick={() => setEditing(item)}
                          >
                            <Pencil /> Editar
                          </button>
                        </td>
                      )}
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

function AgreementEditModal({
  agreement,
  onClose,
}: {
  agreement: Agreement;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const [error, setError] = useState("");
  const update = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Agreement>(`/api/v1/agreements/${agreement.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      onClose();
      void client.invalidateQueries({ queryKey: ["agreements"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao atualizar convênio.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    update.mutate({
      description: data.get("description"),
      status: data.get("status"),
      planned_amount: data.get("planned") || null,
      agreed_amount: data.get("agreed"),
      committed_amount: data.get("committed"),
      start_date: data.get("start"),
      end_date: data.get("end"),
    });
  }
  return (
    <Modal
      open
      onOpenChange={(value) => !value && onClose()}
      title="Editar convênio"
      description={agreement.agreement_number}
    >
      <form onSubmit={submit}>
        {error && <Feedback type="error">{error}</Feedback>}
        <div className="form-grid">
          <div className="field">
            <label htmlFor="edit-agreement-status">Situação</label>
            <select
              id="edit-agreement-status"
              className="select"
              name="status"
              defaultValue={agreement.status}
            >
              {statusOptions.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <MoneyInput
            id="edit-agreement-planned"
            name="planned"
            label="Valor previsto"
            value={agreement.planned_amount ?? ""}
          />
          <MoneyInput
            id="edit-agreement-agreed"
            name="agreed"
            label="Valor conveniado"
            value={agreement.agreed_amount}
            required
          />
          <MoneyInput
            id="edit-agreement-committed"
            name="committed"
            label="Valor empenhado"
            value={agreement.committed_amount}
            required
          />
          <div className="field">
            <label htmlFor="edit-agreement-start">Início</label>
            <input
              id="edit-agreement-start"
              className="input"
              name="start"
              type="date"
              defaultValue={agreement.start_date}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="edit-agreement-end">Fim</label>
            <input
              id="edit-agreement-end"
              className="input"
              name="end"
              type="date"
              defaultValue={agreement.end_date}
              required
            />
          </div>
          <div className="field wide">
            <label htmlFor="edit-agreement-description">Objeto</label>
            <textarea
              id="edit-agreement-description"
              className="textarea"
              name="description"
              defaultValue={agreement.description}
              required
            />
          </div>
        </div>
        <div className="form-actions">
          <button className="button" disabled={update.isPending}>
            {update.isPending ? "Salvando..." : "Salvar alterações"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function MoneyInput({
  id,
  name,
  label,
  value,
  required = false,
}: {
  id: string;
  name: string;
  label: string;
  value: string;
  required?: boolean;
}) {
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        className="input"
        name={name}
        type="number"
        min="0"
        step="0.01"
        defaultValue={value}
        required={required}
      />
    </div>
  );
}

interface History {
  agreement_id: string;
  items: Array<{
    event_type: string;
    event_date: string;
    title: string;
    amount: string | null;
    status: string | null;
  }>;
}

export function AgreementDetailPage() {
  const { agreementId = "" } = useParams();
  const agreement = useQuery({
    queryKey: ["agreement", agreementId],
    queryFn: () => api<Agreement>(`/api/v1/agreements/${agreementId}`),
  });
  const transfers = useQuery({
    queryKey: ["transfers", agreementId],
    queryFn: () =>
      api<Page<Transfer>>(
        `/api/v1/transfers?agreement_id=${agreementId}&limit=100`,
      ),
  });
  const amendments = useQuery({
    queryKey: ["amendments", agreementId],
    queryFn: () =>
      api<Page<Amendment>>(
        `/api/v1/amendments?agreement_id=${agreementId}&limit=100`,
      ),
  });
  const history = useQuery({
    queryKey: ["history", agreementId],
    queryFn: () => api<History>(`/api/v1/agreements/${agreementId}/history`),
  });
  if (agreement.isLoading) return <LoadingState />;
  if (agreement.isError || !agreement.data)
    return <ErrorState message="Convênio não localizado." />;
  const item = agreement.data;
  return (
    <>
      <PageHeader
        title={item.agreement_number}
        description={`${item.municipality_name} · ${item.agency_name}`}
        actions={
          <Link className="button secondary" to="/convenios">
            Voltar à lista
          </Link>
        }
      />
      <div className="stats-grid">
        <article className="stat-card">
          <span>Valor previsto</span>
          <strong>{formatMoney(item.planned_amount)}</strong>
        </article>
        <article className="stat-card">
          <span>Valor conveniado</span>
          <strong>{formatMoney(item.agreed_amount)}</strong>
        </article>
        <article className="stat-card green">
          <span>Valor efetivo</span>
          <strong>{formatMoney(item.effective_amount)}</strong>
        </article>
        <article className="stat-card amber">
          <span>Empenhado</span>
          <strong>{formatMoney(item.committed_amount)}</strong>
        </article>
        <article className="stat-card green">
          <span>Repassado</span>
          <strong>{formatMoney(item.paid_amount)}</strong>
        </article>
      </div>
      <div className="detail-grid">
        <div className="grid gap-4">
          <Panel title="Dados do convênio">
            <dl className="definition-grid">
              <div>
                <dt>Situação</dt>
                <dd>
                  <StatusBadge status={item.status} />
                </dd>
              </div>
              <div>
                <dt>Vigência</dt>
                <dd>
                  {formatDate(item.start_date)} a {formatDate(item.end_date)}
                </dd>
              </div>
              <div>
                <dt>Município</dt>
                <dd>
                  <Link to={`/municipios/${item.municipality_ibge_code}`}>
                    {item.municipality_name}
                  </Link>
                </dd>
              </div>
              <div>
                <dt>Órgão</dt>
                <dd>{item.agency_name}</dd>
              </div>
              <div className="wide">
                <dt>Objeto</dt>
                <dd>{item.description}</dd>
              </div>
            </dl>
          </Panel>
          <Panel title="Repasses vinculados">
            {!transfers.data?.items.length ? (
              <EmptyState
                title="Sem repasses"
                description="Nenhuma parcela registrada."
              />
            ) : (
              <div className="table-wrap" tabIndex={0}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Parcela</th>
                      <th>Data</th>
                      <th>Situação</th>
                      <th>Valor</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transfers.data.items.map((row) => (
                      <tr key={row.id}>
                        <td>{row.transfer_number}</td>
                        <td>{formatDate(row.transfer_date)}</td>
                        <td>
                          <StatusBadge status={row.status} />
                        </td>
                        <td>{formatMoney(row.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
          <Panel title="Emendas e aditivos">
            {!amendments.data?.items.length ? (
              <EmptyState
                title="Sem emendas"
                description="Nenhum aditivo registrado."
              />
            ) : (
              <div className="table-wrap" tabIndex={0}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Número</th>
                      <th>Tipo</th>
                      <th>Assinatura</th>
                      <th>Acréscimo</th>
                    </tr>
                  </thead>
                  <tbody>
                    {amendments.data.items.map((row) => (
                      <tr key={row.id}>
                        <td>{row.amendment_number}</td>
                        <td>{row.kind}</td>
                        <td>{formatDate(row.signed_at)}</td>
                        <td>{formatMoney(row.amount_delta)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Panel>
        </div>
        <Panel title="Histórico financeiro">
          <div className="grid gap-4">
            {history.data?.items.map((event, index) => (
              <div
                key={`${event.title}-${index}`}
                className="border-l-2 border-slate-200 pl-4"
              >
                <span className="text-xs font-semibold uppercase text-slate-400">
                  {formatDate(event.event_date)} · {event.event_type}
                </span>
                <strong className="mt-1 block text-sm text-slate-700">
                  {event.title}
                </strong>
                {event.amount && (
                  <span className="text-sm text-slate-500">
                    {formatMoney(event.amount)}
                  </span>
                )}
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </>
  );
}
