import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  EmptyState,
  ErrorState,
  formatDate,
  LoadingState,
  PageHeader,
  Pagination,
  Panel,
} from "../components/ui";
import { api, queryString } from "../lib/api";
import type { AuditEvent, Page } from "../lib/types";

export function AuditPage() {
  const [offset, setOffset] = useState(0);
  const [action, setAction] = useState("");
  const [resource, setResource] = useState("");
  const query = useQuery({
    queryKey: ["audit", offset, action, resource],
    queryFn: () =>
      api<Page<AuditEvent>>(
        `/api/v1/audit-events${queryString({ offset, limit: 20, action, resource_type: resource })}`,
      ),
  });
  return (
    <>
      <PageHeader
        title="Auditoria"
        description="Consulte eventos de segurança e mutações com identificador de requisição."
      />
      <Panel>
        <div className="filters">
          <div className="field">
            <label htmlFor="audit-action">Ação</label>
            <input
              id="audit-action"
              className="input"
              placeholder="Ex.: HTTP_POST"
              value={action}
              onChange={(event) => {
                setAction(event.target.value);
                setOffset(0);
              }}
            />
          </div>
          <div className="field">
            <label htmlFor="audit-resource">Recurso</label>
            <input
              id="audit-resource"
              className="input"
              placeholder="Ex.: agreements"
              value={resource}
              onChange={(event) => {
                setResource(event.target.value);
                setOffset(0);
              }}
            />
          </div>
        </div>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar a auditoria." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum evento"
            description="Ajuste os filtros ou realize uma operação auditável."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Data</th>
                    <th>Ator</th>
                    <th>Ação</th>
                    <th>Recurso</th>
                    <th>Identificador</th>
                    <th>Request ID</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>{formatDate(item.created_at, true)}</td>
                      <td>{item.actor_email ?? "Sistema / tentativa"}</td>
                      <td>
                        <span className="table-primary">{item.action}</span>
                      </td>
                      <td>{item.resource_type}</td>
                      <td>{item.resource_id ?? "—"}</td>
                      <td>
                        <code className="text-xs">
                          {item.request_id ?? "—"}
                        </code>
                      </td>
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
