"use client";

import { Suspense } from "react";

import { MobileNav, NavSidebar } from "@/components/nav-sidebar";
import { PeriodPicker } from "@/components/period-picker";
import { ThemeToggle } from "@/components/theme-toggle";
import { UserMenu } from "@/components/user-menu";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen">
      <Suspense fallback={null}>
        <NavSidebar />
      </Suspense>
      <div className="flex flex-1 flex-col">
        <header className="flex h-14 items-center justify-end gap-3 border-b px-4">
          <Suspense fallback={null}>
            <PeriodPicker />
          </Suspense>
          <ThemeToggle />
          <UserMenu />
        </header>
        <Suspense fallback={null}>
          <MobileNav />
        </Suspense>
        <main className="flex-1 p-4 md:p-6">{children}</main>
      </div>
    </div>
  );
}
