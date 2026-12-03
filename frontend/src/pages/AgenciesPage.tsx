import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Pencil, Plus, Search } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useAuth } from "../auth/AuthProvider";
import {
  EmptyState,
  ErrorState,
  Feedback,
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  Panel,
  StatusBadge,
} from "../components/ui";
import { api, ApiError, queryString } from "../lib/api";
import type { Agency, Page } from "../lib/types";

export function AgenciesPage() {
  const { user } = useAuth();
  const canWrite = user?.role.code !== "VIEWER";
  const client = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<Agency | null>(null);
  const [error, setError] = useState("");
  const query = useQuery({
    queryKey: ["agencies", offset, search],
    queryFn: () =>
      api<Page<Agency>>(
        `/api/v1/agencies${queryString({ offset, limit: 20, search })}`,
      ),
  });
  const create = useMutation({
    mutationFn: (payload: Record<string, string>) =>
      api<Agency>("/api/v1/agencies", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setCreating(false);
      void client.invalidateQueries({ queryKey: ["agencies"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao cadastrar órgão.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const data = new FormData(event.currentTarget);
    create.mutate({
      code: String(data.get("code")),
      name: String(data.get("name")),
      acronym: String(data.get("acronym") || ""),
    });
  }
  return (
    <>
      <PageHeader
        title="Órgãos"
        description="Administre as unidades concedentes utilizadas nos convênios demonstrativos."
        actions={
          canWrite ? (
            <Modal
              open={creating}
              onOpenChange={setCreating}
              title="Novo órgão"
              description="Cadastre uma unidade demonstrativa com código exclusivo."
              trigger={
                <button className="button">
                  <Plus /> Novo órgão
                </button>
              }
            >
              <form onSubmit={submit}>
                {error && <Feedback type="error">{error}</Feedback>}
                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="agency-code">Código</label>
                    <input
                      className="input"
                      id="agency-code"
                      name="code"
                      pattern="[A-Z0-9][A-Z0-9_-]*"
                      required
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="agency-acronym">Sigla</label>
                    <input
                      className="input"
                      id="agency-acronym"
                      name="acronym"
                      maxLength={30}
                    />
                  </div>
                  <div className="field wide">
                    <label htmlFor="agency-name">Nome</label>
                    <input
                      className="input"
                      id="agency-name"
                      name="name"
                      required
                      maxLength={200}
                    />
                  </div>
                </div>
                <div className="form-actions">
                  <button className="button" disabled={create.isPending}>
                    {create.isPending ? "Salvando..." : "Cadastrar órgão"}
                  </button>
                </div>
              </form>
            </Modal>
          ) : undefined
        }
      />
      {editing && (
        <AgencyEditModal agency={editing} onClose={() => setEditing(null)} />
      )}
      <Panel>
        <div className="filters">
          <div className="field flex-1">
            <label htmlFor="agency-search">Pesquisar</label>
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                id="agency-search"
                className="input pl-9"
                placeholder="Nome, código ou sigla"
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setOffset(0);
                }}
              />
            </div>
          </div>
        </div>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar os órgãos." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum órgão encontrado"
            description="Cadastre um órgão ou ajuste a pesquisa."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Órgão</th>
                    <th>Código</th>
                    <th>Sigla</th>
                    <th>Situação</th>
                    <th>Proveniência</th>
                    {canWrite && <th>Ações</th>}
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <span className="table-primary">{item.name}</span>
                      </td>
                      <td>{item.code}</td>
                      <td>{item.acronym ?? "—"}</td>
                      <td>
                        <StatusBadge
                          status={item.active ? "active" : "cancelled"}
                        />
                      </td>
                      <td>{item.synthetic ? "Demonstrativo" : "Referência"}</td>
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

function AgencyEditModal({
  agency,
  onClose,
}: {
  agency: Agency;
  onClose: () => void;
}) {
  const client = useQueryClient();
  const [error, setError] = useState("");
  const update = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Agency>(`/api/v1/agencies/${agency.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      onClose();
      void client.invalidateQueries({ queryKey: ["agencies"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao atualizar órgão.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    update.mutate({
      name: data.get("name"),
      acronym: data.get("acronym") || null,
      active: data.get("active") === "true",
    });
  }
  return (
    <Modal
      open
      onOpenChange={(value) => !value && onClose()}
      title="Editar órgão"
      description={`Atualize ${agency.code} sem alterar sua chave de negócio.`}
    >
      <form onSubmit={submit}>
        {error && <Feedback type="error">{error}</Feedback>}
        <div className="form-grid">
          <div className="field wide">
            <label htmlFor="edit-agency-name">Nome</label>
            <input
              id="edit-agency-name"
              className="input"
              name="name"
              defaultValue={agency.name}
              maxLength={200}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="edit-agency-acronym">Sigla</label>
            <input
              id="edit-agency-acronym"
              className="input"
              name="acronym"
              defaultValue={agency.acronym ?? ""}
              maxLength={30}
            />
          </div>
          <div className="field">
            <label htmlFor="edit-agency-active">Situação</label>
            <select
              id="edit-agency-active"
              className="select"
              name="active"
              defaultValue={String(agency.active)}
            >
              <option value="true">Ativo</option>
              <option value="false">Inativo</option>
            </select>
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
