"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { use } from "react";

import { ProtectedShell } from "@/components/protected-shell";

export default function ProjectLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const pathname = usePathname();

  const tabs = [
    { href: `/projects/${id}`, label: "Visão geral" },
    { href: `/projects/${id}/ai`, label: "AI Lab" },
    { href: `/projects/${id}/quantum`, label: "Quantum Lab" },
    { href: `/projects/${id}/hybrid`, label: "Hybrid Lab" },
  ];

  return (
    <ProtectedShell>
      <div className="space-y-6">
        <Link href="/dashboard" className="text-sm text-zinc-500 underline">
          ← Todos os projetos
        </Link>
        <nav className="flex gap-4 border-b border-zinc-200 text-sm">
          {tabs.map((tab) => (
            <Link
              key={tab.href}
              href={tab.href}
              className={`-mb-px border-b-2 px-1 py-2 ${
                pathname === tab.href
                  ? "border-zinc-900 font-medium text-zinc-900"
                  : "border-transparent text-zinc-500 hover:text-zinc-900"
              }`}
            >
              {tab.label}
            </Link>
          ))}
        </nav>
        {children}
      </div>
    </ProtectedShell>
  );
}
