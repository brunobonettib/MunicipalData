/* eslint-disable react-refresh/only-export-components */
import * as Dialog from "@radix-ui/react-dialog";
import { AlertCircle, CheckCircle2, X } from "lucide-react";
import type { ReactNode } from "react";
export { formatMoney } from "../lib/money";

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <header className="page-header">
      <div>
        <p className="eyebrow">MunicipalData</p>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}

export function Panel({
  title,
  subtitle,
  children,
  className = "",
}: {
  title?: string;
  subtitle?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      {title && (
        <div className="panel-heading">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>
        </div>
      )}
      <div className="panel-content">{children}</div>
    </section>
  );
}

export function LoadingState({
  label = "Carregando dados",
}: {
  label?: string;
}) {
  return (
    <div className="state-box" role="status">
      <span className="spinner" />
      <p>{label}...</p>
    </div>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="state-box">
      <div className="state-icon">0</div>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

export function ErrorState({
  message,
  retry,
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <div className="state-box error-state" role="alert">
      <AlertCircle />
      <h3>Não foi possível carregar</h3>
      <p>{message}</p>
      {retry && (
        <button className="button secondary" onClick={retry}>
          Tentar novamente
        </button>
      )}
    </div>
  );
}

export function Feedback({
  type,
  children,
}: {
  type: "success" | "error";
  children: ReactNode;
}) {
  return (
    <div className={`feedback ${type}`} role="status">
      {type === "success" ? <CheckCircle2 /> : <AlertCircle />}
      <span>{children}</span>
    </div>
  );
}

export function Modal({
  trigger,
  title,
  description,
  children,
  open,
  onOpenChange,
}: {
  trigger?: ReactNode;
  title: string;
  description: string;
  children: ReactNode;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      {trigger && <Dialog.Trigger asChild>{trigger}</Dialog.Trigger>}
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content className="dialog-content">
          <div>
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Description>{description}</Dialog.Description>
          </div>
          <Dialog.Close className="icon-button" aria-label="Fechar">
            <X />
          </Dialog.Close>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function Pagination({
  offset,
  limit,
  total,
  onChange,
}: {
  offset: number;
  limit: number;
  total: number;
  onChange: (offset: number) => void;
}) {
  const first = total ? offset + 1 : 0;
  const last = Math.min(offset + limit, total);
  return (
    <div className="pagination">
      <span>
        {first}–{last} de {total}
      </span>
      <div>
        <button
          className="button secondary small"
          disabled={offset === 0}
          onClick={() => onChange(Math.max(0, offset - limit))}
        >
          Anterior
        </button>
        <button
          className="button secondary small"
          disabled={offset + limit >= total}
          onClick={() => onChange(offset + limit)}
        >
          Próxima
        </button>
      </div>
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const normalized = status.toLowerCase();
  const positive = [
    "active",
    "paid",
    "completed",
    "completed_with_errors",
  ].includes(normalized);
  const warning = ["planned", "scheduled", "suspended"].includes(normalized);
  const label: Record<string, string> = {
    active: "Ativo",
    paid: "Pago",
    completed: "Concluído",
    completed_with_errors: "Concluído com alertas",
    planned: "Planejado",
    scheduled: "Agendado",
    suspended: "Suspenso",
    cancelled: "Cancelado",
    failed: "Falhou",
  };
  return (
    <span
      className={`status-badge ${positive ? "positive" : warning ? "warning" : "negative"}`}
    >
      {label[normalized] ?? status}
    </span>
  );
}

export function formatDate(value: string | null | undefined, withTime = false) {
  if (!value) return "—";
  return new Intl.DateTimeFormat(
    "pt-BR",
    withTime
      ? { dateStyle: "short", timeStyle: "short" }
      : { dateStyle: "short", timeZone: "UTC" },
  ).format(new Date(value));
}
