import type { ReactNode } from "react";
import { useState } from "react";

type NavItem = {
  id: string;
  label: string;
  icon: ReactNode;
  href: string;
};

type Props = {
  health: string;
  studyCount: number;
  calibratedCount: number;
  activeSection: string;
  onSectionChange: (id: string) => void;
};

export function Sidebar({ health, studyCount, calibratedCount, activeSection, onSectionChange }: Props) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems: NavItem[] = [
    { id: "dashboard", label: "Dashboard", icon: <IconGrid />, href: "#dashboard" },
    { id: "new-study", label: "Nuevo estudio", icon: <IconPlus />, href: "#new-study" },
    { id: "studies", label: "Estudios", icon: <IconList />, href: "#studies" },
    { id: "validation", label: "Validacion", icon: <IconChart />, href: "#validation" },
  ];

  const healthColor =
    health === "ok" || health === "healthy"
      ? "bg-emerald-400"
      : health === "checking"
        ? "bg-amber-400"
        : "bg-red-400";

  return (
    <>
      {/* Mobile toggle */}
      <button
        onClick={() => setMobileOpen((v) => !v)}
        className="fixed left-4 top-4 z-50 inline-flex items-center justify-center rounded-2xl border border-input-border bg-card p-2.5 shadow-glow lg:hidden"
        aria-label="Abrir menu"
      >
        {mobileOpen ? <IconX /> : <IconMenu />}
      </button>

      {/* Overlay (mobile) */}
      {mobileOpen ? (
        <div
          className="fixed inset-0 z-30 bg-black/20 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      {/* Sidebar panel */}
      <aside
        className={[
          "fixed inset-y-0 left-0 z-40 flex w-60 flex-col bg-card border-r border-input-border transition-transform duration-200",
          "lg:static lg:translate-x-0 lg:transition-none",
          mobileOpen ? "translate-x-0 shadow-2xl" : "-translate-x-full",
        ].join(" ")}
      >
        {/* Brand */}
        <div className="border-b border-input-border px-5 py-5">
          <p className="text-[10px] uppercase tracking-[0.32em] text-input-text">ProSoft</p>
          <p className="mt-0.5 text-sm font-semibold text-title-h1">ElectroLab Analytics</p>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto px-3 py-4">
          <p className="mb-2 px-2 text-[10px] uppercase tracking-[0.28em] text-input-text">Menu</p>
          <ul className="grid gap-1">
            {navItems.map((item) => (
              <li key={item.id}>
                <a
                  href={item.href}
                  onClick={() => {
                    onSectionChange(item.id);
                    setMobileOpen(false);
                  }}
                  className={[
                    "flex items-center gap-3 rounded-2xl px-3 py-2.5 text-sm font-medium transition",
                    activeSection === item.id
                      ? "bg-title-h1/10 text-title-h1"
                      : "text-input-text hover:bg-input-bg hover:text-title-h2",
                  ].join(" ")}
                >
                  <span className="shrink-0">{item.icon}</span>
                  {item.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        {/* Status footer */}
        <div className="border-t border-input-border px-4 py-4">
          <p className="mb-3 text-[10px] uppercase tracking-[0.28em] text-input-text">Sistema</p>
          <div className="grid gap-2">
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2 text-input-text">
                <span className={`h-2 w-2 rounded-full ${healthColor}`} />
                Backend
              </div>
              <span className="font-medium text-title-h2">{health}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-input-text">Estudios</span>
              <span className="font-semibold text-title-h2">{studyCount}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-input-text">Calibrados</span>
              <span className="font-semibold text-emerald-600">{calibratedCount}</span>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

// ── SVG Icons ──────────────────────────────────────────────

const SVG = (props: { children: ReactNode }) => (
  <svg
    viewBox="0 0 24 24"
    fill="none"
    className="h-4 w-4"
    stroke="currentColor"
    strokeWidth={2}
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    {props.children}
  </svg>
);

function IconGrid() {
  return (
    <SVG>
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </SVG>
  );
}

function IconPlus() {
  return (
    <SVG>
      <path d="M12 5v14M5 12h14" />
    </SVG>
  );
}

function IconList() {
  return (
    <SVG>
      <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />
    </SVG>
  );
}

function IconChart() {
  return (
    <SVG>
      <path d="M3 3v18h18" />
      <path d="M7 16l4-4 4 4 4-6" />
    </SVG>
  );
}

function IconMenu() {
  return (
    <SVG>
      <path d="M4 6h16M4 12h16M4 18h16" />
    </SVG>
  );
}

function IconX() {
  return (
    <SVG>
      <path d="M18 6L6 18M6 6l12 12" />
    </SVG>
  );
}
