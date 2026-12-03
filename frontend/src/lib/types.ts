export type Role = "ADMIN" | "ANALYST" | "VIEWER";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: { code: Role; name: string; description: string };
  active: boolean;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}

export interface Municipality {
  id: string;
  ibge_code: string;
  name: string;
  region: string;
  state: "SC";
  population: number | null;
  data_source: "manual" | "ibge";
  created_at: string;
  updated_at: string;
}

export interface Agency {
  id: string;
  code: string;
  name: string;
  acronym: string | null;
  active: boolean;
  synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface Agreement {
  id: string;
  municipality_id: string;
  municipality_ibge_code: string;
  municipality_name: string;
  agency_id: string;
  agency_code: string;
  agency_name: string;
  import_id: string | null;
  external_id: string | null;
  agreement_number: string;
  description: string;
  status: "PLANNED" | "ACTIVE" | "COMPLETED" | "CANCELLED" | "SUSPENDED";
  planned_amount: string | null;
  agreed_amount: string;
  committed_amount: string;
  effective_amount: string;
  paid_amount: string;
  start_date: string;
  end_date: string;
  synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface Transfer {
  id: string;
  agreement_id: string;
  agreement_number: string;
  municipality_name: string;
  transfer_number: string;
  amount: string;
  transfer_date: string;
  status: "SCHEDULED" | "PAID" | "CANCELLED";
  note: string | null;
  synthetic: boolean;
  created_at: string;
  updated_at: string;
}

export interface Amendment {
  id: string;
  agreement_id: string;
  agreement_number: string;
  amendment_number: string;
  kind: "VALUE" | "TERM" | "BOTH";
  amount_delta: string | null;
  new_end_date: string | null;
  signed_at: string;
  description: string;
  synthetic: boolean;
  created_at: string;
}

export interface Metric {
  label: string;
  value: string;
}
export interface Dashboard {
  municipality_count: number;
  agreement_count: number;
  active_agreement_count: number;
  import_count: number;
  invalid_record_count: number;
  agreed_amount: string;
  effective_amount: string;
  committed_amount: string;
  paid_amount: string;
  scheduled_amount: string;
  monthly_paid: Metric[];
  by_region: Metric[];
  by_status: Metric[];
  top_municipalities: Metric[];
}

export interface FileImport {
  id: string;
  file_name: string;
  file_hash: string;
  file_size: number;
  status: "completed" | "completed_with_errors" | "failed";
  total_records: number;
  valid_records: number;
  invalid_records: number;
  duplicate_records: number;
  created_at: string;
  processed_at: string;
  idempotent_replay: boolean;
}

export interface ImportPreview {
  import_id: string;
  rows: Array<{ source_row: number; payload: Record<string, unknown> }>;
  issues: Array<{
    row_number: number | null;
    field: string | null;
    code: string;
    description: string;
  }>;
  row_offset: number;
  row_limit: number;
  issue_offset: number;
  issue_limit: number;
}

export interface AuditEvent {
  id: string;
  actor_user_id: string | null;
  actor_email: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  request_id: string | null;
  ip_address: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface ApiErrorPayload {
  code: string;
  message: string;
  details?: Array<{ field: string; message: string }>;
}
