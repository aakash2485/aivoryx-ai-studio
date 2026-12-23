"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import React, { useEffect } from "react";
import { LayoutDashboard, LogOut, Shield, User, Users, Briefcase } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { LoadingState } from "@/components/ui/Primitives";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) router.push("/login");
  }, [loading, user, router]);

  if (loading) return <div className="section-container py-20"><LoadingState label="Checking session..." /></div>;
  if (!user) return null;

  const navItems = [
    ...(user.role === "super_admin" ? [{ href: "/dashboard/admin", label: "Admin Panel", icon: Shield }] : []),
    ...(user.role === "employee" || user.role === "super_admin" ? [{ href: "/dashboard/employee", label: "Employee Panel", icon: Briefcase }] : []),
    { href: "/dashboard/client", label: "Client Panel", icon: Users },
    { href: "/dashboard/profile", label: "Profile & Security", icon: User },
  ];

  return (
    <div className="section-container py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-500/15 pb-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-violet-600 text-white">
            <LayoutDashboard className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-lg font-bold">{user.full_name}</div>
            <div className="text-xs opacity-65 capitalize">{user.role.replace("_", " ")} · {user.email}</div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  active ? "bg-gradient-to-r from-cyan-500 to-violet-600 text-white" : "glass opacity-80 hover:opacity-100"
                }`}
              >
                <Icon className="h-3.5 w-3.5" /> {item.label}
              </Link>
            );
          })}
          <button
            type="button"
            onClick={async () => {
              await logout();
              router.push("/");
            }}
            className="btn-secondary !py-2 !px-3 !text-xs text-rose-400"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </div>
      {children}
    </div>
  );
}
