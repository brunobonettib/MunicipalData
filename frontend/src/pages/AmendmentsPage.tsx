import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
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
} from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { Agreement, Amendment, Page } from "../lib/types";

export function AmendmentsPage() {
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  const [kind, setKind] = useState("VALUE");
  const query = useQuery({
    queryKey: ["amendments", offset],
    queryFn: () =>
      api<Page<Amendment>>(`/api/v1/amendments?offset=${offset}&limit=20`),
  });
  const agreements = useQuery({
    queryKey: ["agreements", "amendments"],
    queryFn: () => api<Page<Agreement>>("/api/v1/agreements?limit=100"),
  });
  const create = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Amendment>("/api/v1/amendments", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setOpen(false);
      void queryClient.invalidateQueries({ queryKey: ["amendments"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao registrar emenda.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const data = new FormData(event.currentTarget);
    create.mutate({
      agreement_id: data.get("agreement"),
      amendment_number: data.get("number"),
      kind: data.get("kind"),
      amount_delta: ["VALUE", "BOTH"].includes(kind)
        ? data.get("amount")
        : null,
      new_end_date: ["TERM", "BOTH"].includes(kind) ? data.get("end") : null,
      signed_at: data.get("signed"),
      description: data.get("description"),
    });
  }
  return (
    <>
      <PageHeader
        title="Emendas e aditivos"
        description="Registre alterações de valor e prazo com rastreabilidade financeira."
        actions={
          canWrite ? (
            <Modal
              open={open}
              onOpenChange={setOpen}
              title="Nova emenda"
              description="Informe valor, prazo ou ambos conforme o tipo escolhido."
              trigger={
                <button className="button">
                  <Plus /> Nova emenda
                </button>
              }
            >
              <form onSubmit={submit}>
                {error && <Feedback type="error">{error}</Feedback>}
                <div className="form-grid">
                  <div className="field wide">
                    <label htmlFor="amendment-agreement">Convênio</label>
                    <select
                      id="amendment-agreement"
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
                    <label htmlFor="amendment-number">Número</label>
                    <input
                      id="amendment-number"
                      className="input"
                      name="number"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="amendment-kind">Tipo</label>
                    <select
                      id="amendment-kind"
                      className="select"
                      name="kind"
                      value={kind}
                      onChange={(event) => setKind(event.target.value)}
                    >
                      <option value="VALUE">Valor</option>
                      <option value="TERM">Prazo</option>
                      <option value="BOTH">Valor e prazo</option>
                    </select>
                  </div>
                  {["VALUE", "BOTH"].includes(kind) && (
                    <div className="field">
                      <label htmlFor="amendment-amount">
                        Variação de valor
                      </label>
                      <input
                        id="amendment-amount"
                        className="input"
                        name="amount"
                        type="number"
                        step="0.01"
                        required
                      />
                    </div>
                  )}
                  {["TERM", "BOTH"].includes(kind) && (
                    <div className="field">
                      <label htmlFor="amendment-end">Nova data final</label>
                      <input
                        id="amendment-end"
                        className="input"
                        name="end"
                        type="date"
                        required
                      />
                    </div>
                  )}
                  <div className="field">
                    <label htmlFor="amendment-signed">Assinatura</label>
                    <input
                      id="amendment-signed"
                      className="input"
                      name="signed"
                      type="date"
                      required
                    />
                  </div>
                  <div className="field wide">
                    <label htmlFor="amendment-description">Descrição</label>
                    <textarea
                      id="amendment-description"
                      className="textarea"
                      name="description"
                      required
                    />
                  </div>
                </div>
                <div className="form-actions">
                  <button className="button" disabled={create.isPending}>
                    {create.isPending ? "Salvando..." : "Registrar emenda"}
                  </button>
                </div>
              </form>
            </Modal>
          ) : undefined
        }
      />
      <Panel>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar as emendas." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhuma emenda encontrada"
            description="Registre um aditivo para acompanhar alterações."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Emenda</th>
                    <th>Convênio</th>
                    <th>Tipo</th>
                    <th>Assinatura</th>
                    <th>Variação</th>
                    <th>Novo fim</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <span className="table-primary">
                          {item.amendment_number}
                        </span>
                        <span className="table-secondary">
                          {item.description}
                        </span>
                      </td>
                      <td>
                        <Link to={`/convenios/${item.agreement_id}`}>
                          {item.agreement_number}
                        </Link>
                      </td>
                      <td>{item.kind}</td>
                      <td>{formatDate(item.signed_at)}</td>
                      <td>
                        {item.amount_delta
                          ? formatMoney(item.amount_delta)
                          : "—"}
                      </td>
                      <td>{formatDate(item.new_end_date)}</td>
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
