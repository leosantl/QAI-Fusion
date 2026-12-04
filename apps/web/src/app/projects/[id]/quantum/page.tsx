"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { use, useState } from "react";

import {
  ApiError,
  createCircuit,
  executeCircuit,
  listBackends,
  type CircuitExecutionResponse,
  type CircuitResponse,
} from "@/lib/api-client";

const TEMPLATES = [
  { value: "bell", label: "Bell state (2 qubits, emaranhado máximo)" },
  { value: "ghz", label: "GHZ state (N qubits, correlação total)" },
  { value: "superposition", label: "Superposição (N qubits, Hadamard)" },
  { value: "parametrized", label: "Ansatz parametrizado (RY + CX em cadeia)" },
];

export default function QuantumLabPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: projectId } = use(params);

  const backendsQuery = useQuery({ queryKey: ["backends"], queryFn: listBackends });

  const [template, setTemplate] = useState("bell");
  const [numQubits, setNumQubits] = useState(3);
  const [shots, setShots] = useState(1024);
  const [error, setError] = useState<string | null>(null);
  const [circuit, setCircuit] = useState<CircuitResponse | null>(null);
  const [execution, setExecution] = useState<CircuitExecutionResponse | null>(null);

  const runMutation = useMutation({
    mutationFn: async () => {
      const createdCircuit = await createCircuit({
        project_id: projectId,
        name: `${template}-${Date.now()}`,
        template,
        template_params: template === "bell" ? {} : { num_qubits: numQubits },
      });
      const result = await executeCircuit(createdCircuit.id, shots);
      return { createdCircuit, result };
    },
    onSuccess: ({ createdCircuit, result }) => {
      setCircuit(createdCircuit);
      setExecution(result);
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Falha ao executar circuito.");
    },
  });

  function handleRun(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    runMutation.mutate();
  }

  const maxCount = execution?.counts_json
    ? Math.max(...Object.values(execution.counts_json))
    : 0;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Quantum Lab</h1>
        <p className="text-sm text-zinc-500">
          Construa um circuito a partir de um template e execute-o no simulador Qiskit Aer.
        </p>
      </div>

      <section className="space-y-2 rounded border border-zinc-200 bg-white p-4 text-sm">
        {backendsQuery.data?.map((backend) => (
          <p key={backend.name}>
            <span className="font-medium">{backend.name}</span> ({backend.kind}) —{" "}
            {backend.available ? (
              <span className="text-green-700">disponível</span>
            ) : (
              <span className="text-zinc-500">indisponível — {backend.description}</span>
            )}
          </p>
        ))}
      </section>

      <form
        onSubmit={handleRun}
        className="space-y-4 rounded border border-zinc-200 bg-white p-6"
      >
        <div className="grid grid-cols-3 gap-4">
          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="template">
              Template
            </label>
            <select
              id="template"
              value={template}
              onChange={(e) => setTemplate(e.target.value)}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            >
              {TEMPLATES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          {template !== "bell" && (
            <div className="space-y-1">
              <label className="block text-sm text-zinc-700" htmlFor="num_qubits">
                Nº de qubits
              </label>
              <input
                id="num_qubits"
                type="number"
                min={1}
                max={10}
                value={numQubits}
                onChange={(e) => setNumQubits(Number(e.target.value))}
                className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
              />
            </div>
          )}

          <div className="space-y-1">
            <label className="block text-sm text-zinc-700" htmlFor="shots">
              Shots
            </label>
            <input
              id="shots"
              type="number"
              min={1}
              max={20000}
              value={shots}
              onChange={(e) => setShots(Number(e.target.value))}
              className="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={runMutation.isPending}
          className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
        >
          {runMutation.isPending ? "Executando…" : "Construir e executar"}
        </button>
        {error && <p className="text-sm text-red-700">{error}</p>}
      </form>

      {circuit && execution && (
        <section className="space-y-4 rounded border border-zinc-200 bg-white p-6">
          <h2 className="font-medium text-zinc-900">Resultado</h2>
          <p className="text-sm text-zinc-600">
            {circuit.num_qubits} qubits · profundidade {circuit.depth} · {circuit.gate_count}{" "}
            operações · status {execution.status} · {execution.execution_time_ms}ms
          </p>

          {execution.counts_json && (
            <div className="space-y-1">
              {Object.entries(execution.counts_json)
                .sort((a, b) => b[1] - a[1])
                .map(([bitstring, count]) => (
                  <div key={bitstring} className="flex items-center gap-2 text-sm">
                    <span className="w-24 font-mono text-zinc-700">{bitstring}</span>
                    <div className="h-4 flex-1 rounded bg-zinc-100">
                      <div
                        className="h-4 rounded bg-zinc-900"
                        style={{ width: `${(count / maxCount) * 100}%` }}
                      />
                    </div>
                    <span className="w-16 text-right text-zinc-500">{count}</span>
                  </div>
                ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
