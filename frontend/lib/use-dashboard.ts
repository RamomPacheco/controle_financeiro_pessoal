"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api-client";
import type { DashboardSummary, MonthHistoryPoint } from "@/lib/types";

interface DashboardData {
  summary: DashboardSummary | null;
  history: MonthHistoryPoint[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useDashboard(year: number, month: number): DashboardData {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [history, setHistory] = useState<MonthHistoryPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    // Fetch-on-deps-change: resetting loading/error here (not derived state) is the
    // standard pattern; the lint rule doesn't special-case data fetching.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoading(true);
    setError(null);

    Promise.all([api.dashboard.summary(year, month), api.dashboard.history(6)])
      .then(([summaryData, historyData]) => {
        if (cancelled) return;
        setSummary(summaryData);
        setHistory(historyData);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Erro ao carregar o dashboard.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [year, month, tick]);

  return { summary, history, loading, error, refresh: () => setTick((t) => t + 1) };
}
