const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

const TOKEN_STORAGE_KEY = "qai_fusion_access_token";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

function extractErrorMessage(body: unknown): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) =>
          typeof item === "object" && item && "msg" in item
            ? String((item as { msg: unknown }).msg)
            : JSON.stringify(item),
        )
        .join("; ");
    }
  }
  return "Erro inesperado na API.";
}

async function request<T>(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    formData?: FormData;
    token?: string | null;
  } = {},
): Promise<T> {
  const headers: Record<string, string> = {};
  const token = options.token ?? getStoredToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: options.method ?? (body ? "POST" : "GET"),
    headers,
    body,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const parsed = text ? JSON.parse(text) : null;

  if (!response.ok) {
    throw new ApiError(response.status, extractErrorMessage(parsed));
  }

  return parsed as T;
}

// ---- Auth ----

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export function register(payload: {
  organization_name: string;
  full_name: string;
  email: string;
  password: string;
}) {
  return request<TokenResponse>("/auth/register", { method: "POST", body: payload });
}

export function login(payload: { email: string; password: string }) {
  return request<TokenResponse>("/auth/login", { method: "POST", body: payload });
}

export function fetchMe(token: string) {
  return request<UserResponse>("/auth/me", { token });
}

// ---- Projects ----

export interface ProjectResponse {
  id: string;
  organization_id: string;
  owner_id: string | null;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export function listProjects() {
  return request<ProjectResponse[]>("/projects");
}

export function createProject(payload: { name: string; description?: string }) {
  return request<ProjectResponse>("/projects", { method: "POST", body: payload });
}

export function getProject(projectId: string) {
  return request<ProjectResponse>(`/projects/${projectId}`);
}

// ---- Datasets ----

export interface DatasetVersionResponse {
  id: string;
  dataset_id: string;
  version_number: number;
  row_count: number;
  column_count: number;
  checksum_sha256: string;
  is_valid: boolean;
  validation_report_json: Record<string, unknown> | null;
  created_at: string;
}

export interface DatasetResponse {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  created_at: string;
  versions: DatasetVersionResponse[];
}

export async function uploadDataset(payload: {
  project_id: string;
  name: string;
  file: File;
}) {
  const formData = new FormData();
  formData.append("project_id", payload.project_id);
  formData.append("name", payload.name);
  formData.append("file", payload.file);
  return request<DatasetVersionResponse>("/datasets/upload", { method: "POST", formData });
}

export function getDataset(datasetId: string) {
  return request<DatasetResponse>(`/datasets/${datasetId}`);
}

export function listDatasets(projectId: string) {
  return request<DatasetResponse[]>(`/datasets?project_id=${projectId}`);
}

// ---- AI engine ----

export interface AlgorithmInfo {
  name: string;
  display_name: string;
  category: string;
  task_type: string;
  default_hyperparameters: Record<string, unknown>;
}

export interface ExperimentRunResponse {
  id: string;
  experiment_id: string;
  run_number: number;
  status: string;
  backend_type: string;
  backend_name: string;
  algorithm_name: string;
  random_seed: number;
  execution_time_ms: number | null;
  error_message: string | null;
  result_summary_json: Record<string, unknown> | null;
  created_at: string;
}

export function listAlgorithms() {
  return request<AlgorithmInfo[]>("/ai/algorithms");
}

export function trainModel(payload: {
  project_id: string;
  dataset_id: string;
  algorithm_name: string;
  target_column?: string;
  test_size?: number;
  random_seed?: number;
  experiment_name?: string;
}) {
  return request<ExperimentRunResponse>("/ai/train", { method: "POST", body: payload });
}

export function listModelRuns(projectId: string) {
  return request<ExperimentRunResponse[]>(`/ai/models?project_id=${projectId}`);
}

// ---- Quantum engine ----

export interface BackendInfo {
  name: string;
  kind: string;
  description: string;
  available: boolean;
}

export interface CircuitResponse {
  id: string;
  project_id: string;
  name: string;
  template: string | null;
  definition_json: Record<string, unknown>;
  num_qubits: number;
  depth: number;
  gate_count: number;
  created_at: string;
}

export interface CircuitExecutionResponse {
  id: string;
  circuit_id: string;
  backend_name: string;
  shots: number;
  status: string;
  counts_json: Record<string, number> | null;
  execution_time_ms: number | null;
  error_message: string | null;
  created_at: string;
}

export function listBackends() {
  return request<BackendInfo[]>("/quantum/backends");
}

export function createCircuit(payload: {
  project_id: string;
  name: string;
  template: string;
  template_params?: Record<string, unknown>;
}) {
  return request<CircuitResponse>("/quantum/circuits", { method: "POST", body: payload });
}

export function executeCircuit(circuitId: string, shots: number) {
  return request<CircuitExecutionResponse>(`/quantum/circuits/${circuitId}/execute`, {
    method: "POST",
    body: { shots },
  });
}

// ---- Hybrid orchestrator ----

export interface HybridRunResponse {
  experiment_id: string;
  mode: string;
  runs: ExperimentRunResponse[];
  comparison_summary: Record<string, unknown> | null;
}

export function runHybridExperiment(payload: {
  project_id: string;
  dataset_id: string;
  mode: "classical" | "quantum" | "hybrid" | "benchmark";
  algorithm_name?: string;
  target_column?: string;
  feature_columns?: string[];
  max_samples?: number;
  feature_map_reps?: number;
  random_seed?: number;
  experiment_name?: string;
}) {
  return request<HybridRunResponse>("/hybrid/run", { method: "POST", body: payload });
}
