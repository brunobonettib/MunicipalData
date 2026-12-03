import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { AuthProvider } from "./auth/AuthProvider";
import { LoginPage } from "./pages/LoginPage";

function providers(children: React.ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={client}>
      <AuthProvider>{children}</AuthProvider>
    </QueryClientProvider>
  );
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("authentication navigation", () => {
  it("redirects an unauthenticated visitor to login", async () => {
    render(
      providers(
        <MemoryRouter initialEntries={["/"]}>
          <App />
        </MemoryRouter>,
      ),
    );
    expect(
      await screen.findByRole("heading", { name: "Acesse sua conta" }),
    ).toBeInTheDocument();
  });

  it("submits credentials without exposing a bearer token to JavaScript", async () => {
    const user = {
      id: "user-1",
      email: "admin@test.invalid",
      full_name: "Admin Teste",
      role: { code: "ADMIN", name: "Administrador", description: "Administra" },
      active: true,
      last_login_at: null,
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    };
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            code: "authentication_failed",
            message: "No session",
          }),
          { status: 401, headers: { "content-type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ user }), {
          status: 200,
          headers: { "content-type": "application/json" },
        }),
      );
    render(
      providers(
        <MemoryRouter initialEntries={["/login"]}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<h1>Área autenticada</h1>} />
          </Routes>
        </MemoryRouter>,
      ),
    );
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: user.email },
    });
    fireEvent.change(screen.getByLabelText("Senha"), {
      target: { value: "SecurePassword123!" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Entrar com segurança" }),
    );
    expect(
      await screen.findByRole("heading", { name: "Área autenticada" }),
    ).toBeInTheDocument();
    expect(localStorage.getItem("municipaldata.token")).toBeNull();
    await waitFor(() => expect(globalThis.fetch).toHaveBeenCalledTimes(2));
  });
});
