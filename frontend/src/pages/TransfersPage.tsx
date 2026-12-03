import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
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
import type { Agreement, Page, Transfer } from "../lib/types";

export function TransfersPage() {
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [statusFilter, setStatusFilter] = useState("");
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Transfer | null>(null);
  const [error, setError] = useState("");
  const query = useQuery({
    queryKey: ["transfers", offset, statusFilter],
    queryFn: () =>
      api<Page<Transfer>>(
        `/api/v1/transfers${queryString({ offset, limit: 20, transfer_status: statusFilter })}`,
      ),
  });
  const agreements = useQuery({
    queryKey: ["agreements", "active"],
    queryFn: () => api<Page<Agreement>>("/api/v1/agreements?limit=100"),
  });
  const create = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Transfer>("/api/v1/transfers", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setOpen(false);
      void queryClient.invalidateQueries({ queryKey: ["transfers"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao registrar repasse.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const data = new FormData(event.currentTarget);
    create.mutate({
      agreement_id: data.get("agreement"),
      transfer_number: data.get("number"),
      amount: data.get("amount"),
      transfer_date: data.get("date"),
      status: data.get("status"),
      note: data.get("note") || null,
    });
  }
  return (
    <>
      <PageHeader
        title="Repasses financeiros"
        description="Acompanhe parcelas agendadas, pagas e canceladas sem dupla contagem."
        actions={
          canWrite ? (
            <Modal
              open={open}
              onOpenChange={setOpen}
              title="Registrar repasse"
              description="O total ativo não pode exceder o valor efetivo do convênio."
              trigger={
                <button className="button">
                  <Plus /> Novo repasse
                </button>
              }
            >
              <form onSubmit={submit}>
                {error && <Feedback type="error">{error}</Feedback>}
                <div className="form-grid">
                  <div className="field wide">
                    <label htmlFor="transfer-agreement">Convênio</label>
                    <select
                      id="transfer-agreement"
                      className="select"
                      name="agreement"
                      required
                    >
                      <option value="">Selecione</option>
                      {agreements.data?.items.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.agreement_number} · {item.municipality_name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="transfer-number">Número da parcela</label>
                    <input
                      id="transfer-number"
                      className="input"
                      name="number"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="transfer-status">Situação</label>
                    <select
                      id="transfer-status"
                      className="select"
                      name="status"
                    >
                      <option value="SCHEDULED">Agendado</option>
                      <option value="PAID">Pago</option>
                      <option value="CANCELLED">Cancelado</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="transfer-amount">Valor</label>
                    <input
                      id="transfer-amount"
                      className="input"
                      name="amount"
                      type="number"
                      min="0.01"
                      step="0.01"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="transfer-date">Data</label>
                    <input
                      id="transfer-date"
                      className="input"
                      name="date"
                      type="date"
                      required
                    />
                  </div>
                  <div className="field wide">
                    <label htmlFor="transfer-note">Observação</label>
                    <textarea
                      id="transfer-note"
                      className="textarea"
                      name="note"
                    />
                  </div>
                </div>
                <div className="form-actions">
                  <button className="button" disabled={create.isPending}>
                    {create.isPending ? "Salvando..." : "Registrar repasse"}
                  </button>
                </div>
              </form>
            </Modal>
          ) : undefined
        }
      />
      {editing && (
        <TransferEditModal
          transfer={editing}
          onClose={() => setEditing(null)}
        />
      )}
      <Panel>
        <div className="filters">
          <div className="field">
            <label htmlFor="transfer-filter">Situação</label>
            <select
              id="transfer-filter"
              className="select"
              value={statusFilter}
              onChange={(event) => {
                setStatusFilter(event.target.value);
                setOffset(0);
              }}
            >
              <option value="">Todas</option>
              <option value="PAID">Pago</option>
              <option value="SCHEDULED">Agendado</option>
              <option value="CANCELLED">Cancelado</option>
            </select>
          </div>
        </div>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar os repasses." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum repasse encontrado"
            description="Registre uma parcela ou ajuste os filtros."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Repasse</th>
                    <th>Convênio</th>
                    <th>Município</th>
                    <th>Data</th>
                    <th>Situação</th>
                    <th>Valor</th>
                    {canWrite && <th>Ações</th>}
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <span className="table-primary">
                          {item.transfer_number}
                        </span>
                      </td>
                      <td>
                        <Link to={`/convenios/${item.agreement_id}`}>
                          {item.agreement_number}
                        </Link>
                      </td>
                      <td>{item.municipality_name}</td>
                      <td>{formatDate(item.transfer_date)}</td>
                      <td>
                        <StatusBadge status={item.status} />
                      </td>
                      <td>{formatMoney(item.amount)}</td>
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

function TransferEditModal({
  transfer,
  onClose,
}: {
  transfer: Transfer;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const [error, setError] = useState("");
  const update = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Transfer>(`/api/v1/transfers/${transfer.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      onClose();
      void client.invalidateQueries({ queryKey: ["transfers"] });
      void client.invalidateQueries({ queryKey: ["agreements"] });
      void client.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao atualizar repasse.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    update.mutate({
      amount: data.get("amount"),
      transfer_date: data.get("date"),
      status: data.get("status"),
      note: data.get("note") || null,
    });
  }
  return (
    <Modal
      open
      onOpenChange={(value) => !value && onClose()}
      title="Editar repasse"
      description={transfer.transfer_number}
    >
      <form onSubmit={submit}>
        {error && <Feedback type="error">{error}</Feedback>}
        <div className="form-grid">
          <div className="field">
            <label htmlFor="edit-transfer-amount">Valor</label>
            <input
              id="edit-transfer-amount"
              className="input"
              name="amount"
              type="number"
              min="0.01"
              step="0.01"
              defaultValue={transfer.amount}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="edit-transfer-date">Data</label>
            <input
              id="edit-transfer-date"
              className="input"
              name="date"
              type="date"
              defaultValue={transfer.transfer_date}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="edit-transfer-status">Situação</label>
            <select
              id="edit-transfer-status"
              className="select"
              name="status"
              defaultValue={transfer.status}
            >
              <option value="SCHEDULED">Agendado</option>
              <option value="PAID">Pago</option>
              <option value="CANCELLED">Cancelado</option>
            </select>
          </div>
          <div className="field wide">
            <label htmlFor="edit-transfer-note">Observação</label>
            <textarea
              id="edit-transfer-note"
              className="textarea"
              name="note"
              defaultValue={transfer.note ?? ""}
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
