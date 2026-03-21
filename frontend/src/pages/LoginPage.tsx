import type { FormEvent } from "react";

type Props = {
  onLogin: () => void;
};

const FIELD_CLASS =
  "min-w-0 w-full rounded-2xl border border-input-border bg-input-bg px-4 py-3 text-input-text outline-none transition focus:border-title-h1";

export function LoginPage({ onLogin }: Props) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onLogin();
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-input-bg px-5">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <p className="text-xs uppercase tracking-[0.32em] text-title-h1">ElectroLab Analytics</p>
          <h1 className="mt-3 text-3xl font-semibold text-title-h1">Bienvenido</h1>
          <p className="mt-2 text-sm text-input-text">Ingresa tus credenciales para continuar.</p>
        </div>

        <div className="rounded-[28px] border border-input-border bg-white p-6 shadow-glow">
          <form onSubmit={handleSubmit} className="grid gap-4">
            <label className="grid gap-2 text-sm">
              <span className="text-input-text">Usuario</span>
              <input
                type="text"
                className={FIELD_CLASS}
                placeholder="operador@prosoft.com"
                defaultValue="operador-demo"
              />
            </label>
            <label className="grid gap-2 text-sm">
              <span className="text-input-text">Contrasena</span>
              <input
                type="password"
                className={FIELD_CLASS}
                placeholder="********"
                defaultValue="demo"
              />
            </label>
            <button
              type="submit"
              className="mt-2 inline-flex items-center justify-center rounded-full px-5 py-3 font-semibold text-btn-text shadow-glow transition hover:brightness-110"
              style={{ background: "linear-gradient(90deg, #2F7FD7 0%, #47B4F6 100%)" }}
            >
              Ingresar
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
