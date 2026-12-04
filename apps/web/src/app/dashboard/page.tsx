"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { ProtectedShell } from "@/components/protected-shell";
import { ApiError, createProject, listProjects } from "@/lib/api-client";

export default function DashboardPage() {
  return (
    <ProtectedShell>
      <ProjectsDashboard />
    </ProtectedShell>
  );
}

function ProjectsDashboard() {
  const queryClient = useQueryClient();
  const projectsQuery = useQuery({ queryKey: ["projects"], queryFn: listProjects });

  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: createProject,
    onSuccess: () => {
      setName("");
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Falha ao criar projeto.");
    },
  });

  function handleCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!name.trim()) return;
    createMutation.mutate({ name });
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold text-zinc-900">Projetos</h1>
        <p className="text-sm text-zinc-500">
          Cada projeto agrupa datasets, experimentos e circuitos quânticos.
        </p>
      </div>

      <form onSubmit={handleCreate} className="flex gap-2">
        <input
          id="project_name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Nome do novo projeto"
          className="flex-1 rounded border border-zinc-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
        >
          Criar projeto
        </button>
      </form>
      {error && <p className="text-sm text-red-700">{error}</p>}

      {projectsQuery.isLoading && (
        <p className="text-sm text-zinc-500">Carregando projetos…</p>
      )}
      {projectsQuery.isError && (
        <p className="text-sm text-red-700">Não foi possível carregar os projetos.</p>
      )}

      <ul className="divide-y divide-zinc-200 rounded border border-zinc-200 bg-white">
        {projectsQuery.data?.map((project) => (
          <li key={project.id} className="flex items-center justify-between px-4 py-3">
            <div>
              <p className="font-medium text-zinc-900">{project.name}</p>
              {project.description && (
                <p className="text-sm text-zinc-500">{project.description}</p>
              )}
            </div>
            <Link
              href={`/projects/${project.id}`}
              className="text-sm font-medium text-zinc-700 underline"
            >
              Abrir →
            </Link>
          </li>
        ))}
        {projectsQuery.data?.length === 0 && (
          <li className="px-4 py-6 text-center text-sm text-zinc-500">
            Nenhum projeto ainda. Crie o primeiro acima.
          </li>
        )}
      </ul>
    </div>
  );
}
