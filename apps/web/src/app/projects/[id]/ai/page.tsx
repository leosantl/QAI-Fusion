"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { use, useState } from "react";

import {
  ApiError,
  listAlgorithms,
  listDatasets,
  listModelRuns,
  trainModel,
  type ExperimentRunResponse,
} from "@/lib/api-client";

export default function AiLabPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: projectId } = use(params);
  const queryClient = useQueryClient();

  const algorithmsQuery = useQuery({ queryKey: ["algorithms"], queryFn: listAlgorithms });
  const datasetsQuery = useQuery({
    queryKey: ["datasets", projectId],
    queryFn: () => listDatasets(projectId),
  });
  const runsQuery = useQuery({
    queryKey: ["model-runs", projectId],
    queryFn: () => listModelRuns(projectId),
  });

  const [datasetId, setDatasetId] = useState("");
  const [algorithmName, setAlgorithmName] = useState("");
  const [targetColumn, setTargetColumn] = useState("");
  const [randomSeed, setRandomSeed] = useState(42);
  const [error, setError] = useState<string | null>(null);
  const [lastRun, setLastRun] = useState<ExperimentRunResponse | null>(null);

  const trainMutation = useMutation({
    mutationFn: trainModel,
    onSuccess: (run) => {
      setLastRun(run);
      queryClient.invalidateQueries({ queryKey: ["model-runs", projectId] });
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Falha ao treinar modelo.");
    },
  });

  function handleTrain(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    if (!datasetId || !algorithmName) {
      setError("Selecione um dataset e um algoritmo.");
      return;
    }
    trainMutation.mutate({
      project_id: projectId,
      dataset_id: datasetId,
      algorithm_name: algorithmName,
      target_column: targetColumn || undefined,
      random_seed: randomSeed,
    });
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">AI Lab</h1>
        <p className="text-sm text-zinc-500">
          Treine algoritmos clássicos (scikit-learn) sobre um dataset do projeto.
        </p>
      </div>

      <form
        onSubmit={handleTrain}
        className="space-y-4 rounded border border-zinc-200 bg-white p-6"
      >
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="dataset_id">
              Dataset
            </label>
            <select
              id="dataset_id"
              value={datasetId}
              onChange={(e) => setDatasetId(e.target.value)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            >
              <option value="">Selecione…</option>
              {datasetsQuery.data?.map((dataset) => (
                <option key={dataset.id} value={dataset.id}>
                  {dataset.name}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="algorithm_name">
              Algoritmo
            </label>
            <select
              id="algorithm_name"
              value={algorithmName}
              onChange={(e) => setAlgorithmName(e.target.value)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            >
              <option value="">Selecione…</option>
              {algorithmsQuery.data?.map((algo) => (
                <option key={algo.name} value={algo.name}>
                  {algo.display_name} ({algo.task_type})
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="target_column">
              Coluna-alvo (obrigatória, exceto para k-means)
            </label>
            <input
              id="target_column"
              value={targetColumn}
              onChange={(e) => setTargetColumn(e.target.value)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="random_seed">
              Seed aleatória
            </label>
            <input
              id="random_seed"
              type="number"
              value={randomSeed}
              onChange={(e) => setRandomSeed(Number(e.target.value))}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={trainMutation.isPending}
          className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
        >
          {trainMutation.isPending ? "Treinando…" : "Treinar"}
        </button>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </form>

      {lastRun && (
        <section className="space-y-2 rounded border border-zinc-200 bg-white p-6">
          <h2 className="font-medium text-zinc-900">Resultado</h2>
          <p className="text-sm">
            Status: <span className="font-mono">{lastRun.status}</span>
          </p>
          {lastRun.error_message && (
            <p className="text-sm text-red-700">{lastRun.error_message}</p>
          )}
          {lastRun.result_summary_json && (
            <pre className="overflow-x-auto rounded bg-zinc-50 p-3 text-xs text-zinc-700">
              {JSON.stringify(lastRun.result_summary_json, null, 2)}
            </pre>
          )}
        </section>
      )}

      <section className="space-y-3 rounded border border-zinc-200 bg-white p-6">
        <h2 className="font-medium text-zinc-900">Execuções anteriores</h2>
        <table className="w-full text-left text-sm">
          <thead className="text-zinc-500">
            <tr>
              <th className="pb-2">#</th>
              <th className="pb-2">Algoritmo</th>
              <th className="pb-2">Status</th>
              <th className="pb-2">Tempo (ms)</th>
              <th className="pb-2">Acurácia</th>
            </tr>
          </thead>
          <tbody>
            {runsQuery.data?.map((run) => {
              const metrics = run.result_summary_json?.metrics as
                | Record<string, number>
                | undefined;
              return (
                <tr key={run.id} className="border-t border-zinc-100">
                  <td className="py-2">{run.run_number}</td>
                  <td className="py-2">{run.algorithm_name}</td>
                  <td className="py-2">{run.status}</td>
                  <td className="py-2">{run.execution_time_ms ?? "—"}</td>
                  <td className="py-2">{metrics?.accuracy?.toFixed(3) ?? "—"}</td>
                </tr>
              );
            })}
            {runsQuery.data?.length === 0 && (
              <tr>
                <td colSpan={5} className="py-4 text-center text-zinc-500">
                  Nenhuma execução ainda.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>
    </div>
  );
}
