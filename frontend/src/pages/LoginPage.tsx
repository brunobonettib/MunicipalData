import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Landmark, LockKeyhole } from "lucide-react";
import { useAuth } from "../auth/AuthProvider";
import { ApiError } from "../lib/api";
import { Feedback } from "../components/ui";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to="/" replace />;
  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate((location.state as { from?: string } | null)?.from ?? "/", {
        replace: true,
      });
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? reason.message
          : "Não foi possível entrar agora.",
      );
    } finally {
      setSubmitting(false);
    }
  }
  return (
    <div className="login-page">
      <section className="login-visual">
        <div className="brand">
          <div className="brand-mark">
            <Landmark />
          </div>
          <div>
            <strong>MunicipalData</strong>
            <span>Gestão financeira municipal</span>
          </div>
        </div>
        <div className="login-copy">
          <span className="tag">Dados confiáveis. Decisões claras.</span>
          <h1>Controle financeiro com rastreabilidade.</h1>
          <p>
            Centralize convênios, repasses e importações em uma plataforma
            segura, organizada e auditável.
          </p>
        </div>
        <p className="login-foot">
          Projeto demonstrativo independente • Informações financeiras
          sintéticas
        </p>
      </section>
      <section className="login-form-area">
        <div className="login-card">
          <LockKeyhole className="mb-5 text-[#0e7f6b]" />
          <h2>Acesse sua conta</h2>
          <p>Entre com o usuário local criado pelo administrador.</p>
          {error && <Feedback type="error">{error}</Feedback>}
          <form onSubmit={submit}>
            <div className="field">
              <label htmlFor="email">E-mail</label>
              <input
                className="input"
                id="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="password">Senha</label>
              <input
                className="input"
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </div>
            <button className="button" disabled={submitting}>
              {submitting ? "Validando..." : "Entrar com segurança"}
            </button>
          </form>
          <div className="login-note">
            O acesso é protegido por token com expiração e permissões aplicadas
            pelo backend.
          </div>
        </div>
      </section>
    </div>
  );
}
