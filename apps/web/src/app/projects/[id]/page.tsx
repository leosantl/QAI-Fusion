"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { use, useRef, useState } from "react";

import {
  ApiError,
  getProject,
  listDatasets,
  uploadDataset,
} from "@/lib/api-client";

export default function ProjectOverviewPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id: projectId } = use(params);
  const queryClient = useQueryClient();

  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => getProject(projectId),
  });
  const datasetsQuery = useQuery({
    queryKey: ["datasets", projectId],
    queryFn: () => listDatasets(projectId),
  });

  const [datasetName, setDatasetName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const uploadMutation = useMutation({
    mutationFn: uploadDataset,
    onSuccess: () => {
      setDatasetName("");
      if (fileInputRef.current) fileInputRef.current.value = "";
      queryClient.invalidateQueries({ queryKey: ["datasets", projectId] });
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Falha ao enviar dataset.");
    },
  });

  function handleUpload(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    const file = fileInputRef.current?.files?.[0];
    if (!file || !datasetName.trim()) {
      setError("Informe um nome e selecione um arquivo CSV.");
      return;
    }
    uploadMutation.mutate({ project_id: projectId, name: datasetName, file });
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">
          {projectQuery.data?.name ?? "Projeto"}
        </h1>
        {projectQuery.data?.description && (
          <p className="text-sm text-zinc-500">{projectQuery.data.description}</p>
        )}
      </div>

      <section className="space-y-3 rounded border border-zinc-200 bg-white p-6">
        <h2 className="font-medium text-zinc-900">Enviar dataset (CSV)</h2>
        <form onSubmit={handleUpload} className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="dataset_name">
              Nome
            </label>
            <input
              id="dataset_name"
              value={datasetName}
              onChange={(e) => setDatasetName(e.target.value)}
              className="rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="dataset_file">
              Arquivo CSV
            </label>
            <input
              id="dataset_file"
              ref={fileInputRef}
              type="file"
              accept=".csv"
              className="text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={uploadMutation.isPending}
            className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
          >
            {uploadMutation.isPending ? "Enviando…" : "Enviar"}
          </button>
        </form>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </section>

      <section className="space-y-3 rounded border border-zinc-200 bg-white p-6">
        <h2 className="font-medium text-zinc-900">Datasets do projeto</h2>
        {datasetsQuery.isLoading && (
          <p className="text-sm text-zinc-500">Carregando datasets…</p>
        )}
        <ul className="space-y-2 text-sm">
          {datasetsQuery.data?.map((dataset) => {
            const latest = dataset.versions.at(-1);
            return (
              <li key={dataset.id} className="rounded border border-zinc-100 p-3">
                <p className="font-medium text-zinc-900">{dataset.name}</p>
                {latest && (
                  <>
                    <p className="text-zinc-600">
                      v{latest.version_number} — {latest.row_count} linhas ×{" "}
                      {latest.column_count} colunas —{" "}
                      {latest.is_valid ? (
                        <span className="text-green-700">válido</span>
                      ) : (
                        <span className="text-red-700">com problemas de validação</span>
                      )}
                    </p>
                    {latest.validation_report_json && (
                      <pre className="mt-1 overflow-x-auto rounded bg-zinc-50 p-2 text-xs text-zinc-600">
                        {JSON.stringify(latest.validation_report_json, null, 2)}
                      </pre>
                    )}
                  </>
                )}
              </li>
            );
          })}
          {datasetsQuery.data?.length === 0 && (
            <li className="text-zinc-500">Nenhum dataset enviado ainda.</li>
          )}
        </ul>
      </section>
    </div>
  );
}
