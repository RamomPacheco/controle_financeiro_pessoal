"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useMemo } from "react";

export function usePeriod() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const today = useMemo(() => new Date(), []);
  const year = Number(searchParams.get("year") ?? today.getFullYear());
  const month = Number(searchParams.get("month") ?? today.getMonth() + 1);

  const setPeriod = useCallback(
    (nextYear: number, nextMonth: number) => {
      const params = new URLSearchParams(searchParams.toString());
      params.set("year", String(nextYear));
      params.set("month", String(nextMonth));
      router.push(`${pathname}?${params.toString()}`);
    },
    [pathname, router, searchParams],
  );

  return { year, month, setPeriod };
}
