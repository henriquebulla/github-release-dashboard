const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export interface System {
  id: number;
  nome: string;
  owner: string;
  repo: string;
  tag_pattern: string;
  swagger_service_path: string | null;
  swagger_ui_path: string | null;
  contract_paths: string[] | null;
  queue_config: Record<string, unknown> | null;
}

export type SystemInput = Omit<System, "id">;

export interface CommitInfo {
  sha: string;
  message: string;
  author: string | null;
  date: string | null;
  url: string | null;
}

export interface SwaggerEndpointChange {
  method: string;
  path: string;
  change: string;
  details: string[];
}

export interface SchemaFieldChange {
  field: string;
  change: string; // added | removed | type_changed | required_changed | constraint_changed
  before: string | null;
  after: string | null;
}

export interface SchemaChange {
  name: string;
  change: string;
  fields: SchemaFieldChange[];
}

export interface SwaggerDiff {
  available: boolean;
  error: string | null;
  added_paths: SwaggerEndpointChange[];
  removed_paths: SwaggerEndpointChange[];
  modified_paths: SwaggerEndpointChange[];
  added_schemas: string[];
  removed_schemas: string[];
  modified_schemas: SchemaChange[];
}

export interface QueueChange {
  name: string;
  kind: string;
  source_file: string | null;
  detected_by: string;
}

export interface QueueDiff {
  added: QueueChange[];
  removed: QueueChange[];
}

export interface ContractFileChange {
  path: string;
  change: string; // added | removed | modified
  diff: string | null;
}

export interface ContractDiff {
  available: boolean;
  error: string | null;
  added: ContractFileChange[];
  removed: ContractFileChange[];
  modified: ContractFileChange[];
}

export interface CompareResult {
  system: string;
  base: string;
  head: string;
  base_ref: string;
  head_ref: string;
  total_commits: number;
  commits: CommitInfo[];
  swagger_service: SwaggerDiff;
  swagger_ui: SwaggerDiff;
  queues: QueueDiff;
  contracts: ContractDiff;
}

export interface PlannedItem {
  id?: number;
  titulo: string;
  descricao: string | null;
  tipo: string;
  status: string;
}

export interface ScheduledRelease {
  id: number;
  system_id: number;
  target_version: string;
  data_prevista: string | null;
  status: string;
  items: PlannedItem[];
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  listSystems: () => req<System[]>("/systems"),
  createSystem: (s: SystemInput) =>
    req<System>("/systems", { method: "POST", body: JSON.stringify(s) }),
  deleteSystem: (id: number) =>
    req<void>(`/systems/${id}`, { method: "DELETE" }),
  listTags: (id: number) => req<string[]>(`/systems/${id}/tags`),
  compare: (id: number, base: string, head: string) =>
    req<CompareResult>(
      `/systems/${id}/compare?base=${encodeURIComponent(base)}&head=${encodeURIComponent(head)}`,
    ),
  listSchedules: (systemId: number) =>
    req<ScheduledRelease[]>(`/schedules?system_id=${systemId}`),
  createSchedule: (payload: {
    system_id: number;
    target_version: string;
    data_prevista: string | null;
    items: Omit<PlannedItem, "id">[];
  }) => req<ScheduledRelease>("/schedules", { method: "POST", body: JSON.stringify(payload) }),
  deleteSchedule: (id: number) =>
    req<void>(`/schedules/${id}`, { method: "DELETE" }),
};
