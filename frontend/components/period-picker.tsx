"use client";

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Input } from "@/components/ui/input";
import { MONTHS_PT } from "@/lib/format";
import { usePeriod } from "@/lib/use-period";

export function PeriodPicker() {
  const { year, month, setPeriod } = usePeriod();

  return (
    <div className="flex items-center gap-2">
      <Select value={String(month)} onValueChange={(v) => setPeriod(year, Number(v))}>
        <SelectTrigger className="w-[140px]" size="sm">
          <SelectValue>{(v: string) => MONTHS_PT[Number(v) - 1]}</SelectValue>
        </SelectTrigger>
        <SelectContent>
          {MONTHS_PT.map((label, idx) => (
            <SelectItem key={label} value={String(idx + 1)}>
              {label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <Input
        type="number"
        value={year}
        onChange={(e) => setPeriod(Number(e.target.value), month)}
        className="w-[90px]"
      />
    </div>
  );
}
