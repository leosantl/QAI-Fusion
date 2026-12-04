"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { use, useState } from "react";

import {
  ApiError,
  listAlgorithms,
  listDatasets,
  runHybridExperiment,
  type HybridRunResponse,
} from "@/lib/api-client";

const MODES = [
  { value: "classical", label: "Clássico" },
  { value: "quantum", label: "Quântico" },
  { value: "hybrid", label: "Híbrido" },
  { value: "benchmark", label: "Benchmark" },
] as const;

export default function HybridLabPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: projectId } = use(params);

  const algorithmsQuery = useQuery({ queryKey: ["algorithms"], queryFn: listAlgorithms });
  const datasetsQuery = useQuery({
    queryKey: ["datasets", projectId],
    queryFn: () => listDatasets(projectId),
  });

  const [datasetId, setDatasetId] = useState("");
  const [mode, setMode] = useState<"classical" | "quantum" | "hybrid" | "benchmark">("hybrid");
  const [algorithmName, setAlgorithmName] = useState("");
  const [targetColumn, setTargetColumn] = useState("");
  const [randomSeed, setRandomSeed] = useState(42);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<HybridRunResponse | null>(null);

  const needsAlgorithm = mode === "classical" || mode === "hybrid" || mode === "benchmark";

  const runMutation = useMutation({
    mutationFn: runHybridExperiment,
    onSuccess: (data) => setResult(data),
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Falha ao executar experimento híbrido.");
    },
  });

  function handleRun(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    if (!datasetId) {
      setError("Selecione um dataset.");
      return;
    }
    if (needsAlgorithm && !algorithmName) {
      setError("Selecione um algoritmo clássico para este modo.");
      return;
    }
    runMutation.mutate({
      project_id: projectId,
      dataset_id: datasetId,
      mode,
      algorithm_name: needsAlgorithm ? algorithmName : undefined,
      target_column: targetColumn || undefined,
      random_seed: randomSeed,
    });
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Hybrid Lab</h1>
        <p className="text-sm text-zinc-500">
          Orquestra execuções clássicas e quânticas sob um único experimento compartilhado e
          compara os resultados — sem declarar vantagem geral de nenhum backend.
        </p>
      </div>

      <form
        onSubmit={handleRun}
        className="space-y-4 rounded border border-zinc-200 bg-white p-6"
      >
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="hybrid_dataset_id">
              Dataset
            </label>
            <select
              id="hybrid_dataset_id"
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
            <label className="block text-sm text-zinc-700" htmlFor="hybrid_mode">
              Modo
            </label>
            <select
              id="hybrid_mode"
              value={mode}
              onChange={(e) => setMode(e.target.value as typeof mode)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            >
              {MODES.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>

          {needsAlgorithm && (
            <div className="space-y-1">
              <label className="block text-sm text-zinc-700" htmlFor="hybrid_algorithm_name">
                Algoritmo clássico
              </label>
              <select
                id="hybrid_algorithm_name"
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
          )}

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="hybrid_target_column">
              Coluna-alvo (obrigatória, exceto para k-means)
            </label>
            <input
              id="hybrid_target_column"
              value={targetColumn}
              onChange={(e) => setTargetColumn(e.target.value)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="hybrid_random_seed">
              Seed aleatória
            </label>
            <input
              id="hybrid_random_seed"
              type="number"
              value={randomSeed}
              onChange={(e) => setRandomSeed(Number(e.target.value))}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={runMutation.isPending}
          className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
        >
          {runMutation.isPending ? "Executando…" : "Executar"}
        </button>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </form>

      {result && (
        <section className="space-y-4 rounded border border-zinc-200 bg-white p-6">
          <h2 className="font-medium text-zinc-900">Resultado — modo {result.mode}</h2>

          <table className="w-full text-left text-sm">
            <thead className="text-zinc-500">
              <tr>
                <th className="pb-2">#</th>
                <th className="pb-2">Backend</th>
                <th className="pb-2">Algoritmo</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Acurácia</th>
              </tr>
            </thead>
            <tbody>
              {result.runs.map((run) => {
                const metrics = run.result_summary_json?.metrics as
                  | Record<string, number>
                  | undefined;
                return (
                  <tr key={run.id} className="border-t border-zinc-100">
                    <td className="py-2">{run.run_number}</td>
                    <td className="py-2">{run.backend_type}</td>
                    <td className="py-2">{run.algorithm_name}</td>
                    <td className="py-2">{run.status}</td>
                    <td className="py-2">{metrics?.accuracy?.toFixed(3) ?? "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>

          {result.comparison_summary && (
            <div className="space-y-2">
              <h3 className="text-sm font-medium text-zinc-900">Comparação</h3>
              <pre className="overflow-x-auto rounded bg-zinc-50 p-3 text-xs text-zinc-700">
                {JSON.stringify(result.comparison_summary, null, 2)}
              </pre>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
