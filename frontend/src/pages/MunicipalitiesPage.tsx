import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, queryString } from "../lib/api";
import { sumMoney } from "../lib/money";
import type { Agreement, Municipality, Page } from "../lib/types";
import {
  EmptyState,
  ErrorState,
  formatMoney,
  LoadingState,
  PageHeader,
  Pagination,
  Panel,
  StatusBadge,
} from "../components/ui";

export function MunicipalitiesPage() {
  const [offset, setOffset] = useState(0);
  const [search, setSearch] = useState("");
  const [region, setRegion] = useState("");
  const query = useQuery({
    queryKey: ["municipalities", offset, search, region],
    queryFn: () =>
      api<Page<Municipality>>(
        `/api/v1/municipalities${queryString({ offset, limit: 20, search, region })}`,
      ),
  });
  return (
    <>
      <PageHeader
        title="Municípios"
        description="Consulte o catálogo oficial catarinense e sua posição financeira."
      />
      <Panel>
        <div className="filters">
          <div className="field flex-1">
            <label htmlFor="municipality-search">Pesquisar</label>
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                id="municipality-search"
                className="input pl-9"
                placeholder="Nome ou código IBGE"
                value={search}
                onChange={(event) => {
                  setSearch(event.target.value);
                  setOffset(0);
                }}
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="region">Região imediata</label>
            <input
              id="region"
              className="input"
              placeholder="Ex.: Florianópolis"
              value={region}
              onChange={(event) => {
                setRegion(event.target.value);
                setOffset(0);
              }}
            />
          </div>
        </div>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState
            message="Não foi possível consultar os municípios."
            retry={() => void query.refetch()}
          />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum município encontrado"
            description="Ajuste os filtros de pesquisa."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Município</th>
                    <th>Código IBGE</th>
                    <th>Região</th>
                    <th>População</th>
                    <th>Origem</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <Link to={`/municipios/${item.ibge_code}`}>
                          {item.name}
                        </Link>
                      </td>
                      <td>{item.ibge_code}</td>
                      <td>{item.region}</td>
                      <td>
                        {item.population?.toLocaleString("pt-BR") ??
                          "Não informada"}
                      </td>
                      <td>
                        {item.data_source === "ibge"
                          ? "IBGE oficial"
                          : "Manual"}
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

export function MunicipalityDetailPage() {
  const { ibgeCode = "" } = useParams();
  const municipality = useQuery({
    queryKey: ["municipality", ibgeCode],
    queryFn: () => api<Municipality>(`/api/v1/municipalities/${ibgeCode}`),
  });
  const agreements = useQuery({
    queryKey: ["agreements", ibgeCode],
    queryFn: () =>
      api<Page<Agreement>>(
        `/api/v1/agreements?municipality_ibge_code=${ibgeCode}&limit=100`,
      ),
  });
  if (municipality.isLoading) return <LoadingState />;
  if (municipality.isError || !municipality.data)
    return <ErrorState message="Município não localizado." />;
  const item = municipality.data;
  const total = sumMoney(
    agreements.data?.items.map((agreement) => agreement.paid_amount) ?? [],
  );
  return (
    <>
      <PageHeader
        title={item.name}
        description={`Código IBGE ${item.ibge_code} · ${item.region}, SC`}
        actions={
          <Link className="button secondary" to="/municipios">
            Voltar à lista
          </Link>
        }
      />
      <div className="stats-grid">
        <article className="stat-card">
          <span>Convênios</span>
          <strong>{agreements.data?.total ?? "—"}</strong>
          <small>Registros vinculados</small>
        </article>
        <article className="stat-card green">
          <span>Total recebido</span>
          <strong>{formatMoney(total)}</strong>
          <small>Repasses pagos</small>
        </article>
      </div>
      <div className="detail-grid">
        <Panel title="Convênios do município">
          {agreements.isLoading ? (
            <LoadingState />
          ) : !agreements.data?.items.length ? (
            <EmptyState
              title="Sem convênios"
              description="Não há convênios vinculados a este município."
            />
          ) : (
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Número</th>
                    <th>Órgão</th>
                    <th>Situação</th>
                    <th>Valor efetivo</th>
                  </tr>
                </thead>
                <tbody>
                  {agreements.data.items.map((agreement) => (
                    <tr key={agreement.id}>
                      <td>
                        <Link to={`/convenios/${agreement.id}`}>
                          {agreement.agreement_number}
                        </Link>
                      </td>
                      <td>{agreement.agency_name}</td>
                      <td>
                        <StatusBadge status={agreement.status} />
                      </td>
                      <td>{formatMoney(agreement.effective_amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
        <Panel title="Dados de referência">
          <dl className="definition-grid">
            <div>
              <dt>Nome oficial</dt>
              <dd>{item.name}</dd>
            </div>
            <div>
              <dt>UF</dt>
              <dd>{item.state}</dd>
            </div>
            <div>
              <dt>Região imediata</dt>
              <dd>{item.region}</dd>
            </div>
            <div>
              <dt>População</dt>
              <dd>
                {item.population?.toLocaleString("pt-BR") ?? "Não informada"}
              </dd>
            </div>
            <div>
              <dt>Fonte</dt>
              <dd>
                {item.data_source === "ibge" ? "IBGE" : "Cadastro manual"}
              </dd>
            </div>
          </dl>
        </Panel>
      </div>
    </>
  );
}
