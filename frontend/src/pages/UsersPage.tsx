import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, Pencil, Plus } from "lucide-react";
import { useState, type FormEvent } from "react";
import {
  EmptyState,
  ErrorState,
  Feedback,
  formatDate,
  LoadingState,
  Modal,
  PageHeader,
  Pagination,
  Panel,
  StatusBadge,
} from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { Page, Role, User } from "../lib/types";

export function UsersPage() {
  const queryClient = useQueryClient();
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [error, setError] = useState("");
  const query = useQuery({
    queryKey: ["users", offset],
    queryFn: () => api<Page<User>>(`/api/v1/users?offset=${offset}&limit=20`),
  });
  const create = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<User>("/api/v1/users", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      setCreating(false);
      void queryClient.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError ? reason.message : "Falha ao criar usuário.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const data = new FormData(event.currentTarget);
    create.mutate({
      email: data.get("email"),
      full_name: data.get("name"),
      password: data.get("password"),
      role: data.get("role") as Role,
    });
  }
  return (
    <>
      <PageHeader
        title="Gestão de usuários"
        description="Administre identidades, perfis, status e rotação de senha."
        actions={
          <Modal
            open={creating}
            onOpenChange={setCreating}
            title="Novo usuário"
            description="A senha deve ter 12 caracteres, maiúscula, minúscula e número."
            trigger={
              <button className="button">
                <Plus /> Novo usuário
              </button>
            }
          >
            <form onSubmit={submit}>
              {error && <Feedback type="error">{error}</Feedback>}
              <div className="form-grid">
                <div className="field wide">
                  <label htmlFor="user-name">Nome</label>
                  <input
                    id="user-name"
                    className="input"
                    name="name"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="user-email">E-mail</label>
                  <input
                    id="user-email"
                    className="input"
                    name="email"
                    type="email"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="user-role">Perfil</label>
                  <RoleSelect id="user-role" />
                </div>
                <div className="field wide">
                  <label htmlFor="user-password">Senha inicial</label>
                  <input
                    id="user-password"
                    className="input"
                    name="password"
                    type="password"
                    minLength={12}
                    required
                    autoComplete="new-password"
                  />
                </div>
              </div>
              <div className="form-actions">
                <button className="button" disabled={create.isPending}>
                  {create.isPending ? "Criando..." : "Criar usuário"}
                </button>
              </div>
            </form>
          </Modal>
        }
      />
      {editing && (
        <UserEditModal user={editing} onClose={() => setEditing(null)} />
      )}
      <Panel>
        {query.isLoading ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState message="Não foi possível consultar os usuários." />
        ) : !query.data?.items.length ? (
          <EmptyState
            title="Nenhum usuário"
            description="Crie o primeiro acesso administrativo."
          />
        ) : (
          <>
            <div className="table-wrap" tabIndex={0}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Usuário</th>
                    <th>Perfil</th>
                    <th>Situação</th>
                    <th>Último acesso</th>
                    <th>Criado em</th>
                    <th>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {query.data.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <span className="table-primary">{item.full_name}</span>
                        <span className="table-secondary">{item.email}</span>
                      </td>
                      <td>{item.role.name}</td>
                      <td>
                        <StatusBadge
                          status={item.active ? "active" : "cancelled"}
                        />
                      </td>
                      <td>{formatDate(item.last_login_at, true)}</td>
                      <td>{formatDate(item.created_at, true)}</td>
                      <td>
                        <button
                          className="button secondary small"
                          onClick={() => setEditing(item)}
                        >
                          <Pencil /> Gerenciar
                        </button>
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

function RoleSelect({
  id,
  defaultValue = "VIEWER",
}: {
  id: string;
  defaultValue?: Role;
}) {
  return (
    <select id={id} className="select" name="role" defaultValue={defaultValue}>
      <option value="VIEWER">Consulta</option>
      <option value="ANALYST">Analista</option>
      <option value="ADMIN">Administrador</option>
    </select>
  );
}

function UserEditModal({ user, onClose }: { user: User; onClose: () => void }) {
  const client = useQueryClient();
  const [error, setError] = useState("");
  const update = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<User>(`/api/v1/users/${user.id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => {
      onClose();
      void client.invalidateQueries({ queryKey: ["users"] });
    },
    onError: (reason) =>
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Falha ao atualizar usuário.",
      ),
  });
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const active = data.get("active") === "true";
    if (
      !active &&
      user.active &&
      !window.confirm("Desativar este usuário e revogar sua sessão?")
    )
      return;
    const password = String(data.get("password") || "");
    update.mutate({
      full_name: data.get("name"),
      role: data.get("role"),
      active,
      ...(password ? { password } : {}),
    });
  }
  return (
    <Modal
      open
      onOpenChange={(value) => !value && onClose()}
      title="Gerenciar usuário"
      description={user.email}
    >
      <form onSubmit={submit}>
        {error && <Feedback type="error">{error}</Feedback>}
        <div className="form-grid">
          <div className="field wide">
            <label htmlFor="edit-user-name">Nome</label>
            <input
              id="edit-user-name"
              className="input"
              name="name"
              defaultValue={user.full_name}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="edit-user-role">Perfil</label>
            <RoleSelect id="edit-user-role" defaultValue={user.role.code} />
          </div>
          <div className="field">
            <label htmlFor="edit-user-active">Situação</label>
            <select
              id="edit-user-active"
              className="select"
              name="active"
              defaultValue={String(user.active)}
            >
              <option value="true">Ativo</option>
              <option value="false">Inativo</option>
            </select>
          </div>
          <div className="field wide">
            <label htmlFor="edit-user-password">
              <KeyRound /> Nova senha (opcional)
            </label>
            <input
              id="edit-user-password"
              className="input"
              name="password"
              type="password"
              minLength={12}
              autoComplete="new-password"
            />
          </div>
        </div>
        <div className="form-actions">
          <button className="button" disabled={update.isPending}>
            {update.isPending ? "Salvando..." : "Salvar e aplicar"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
