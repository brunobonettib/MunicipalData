import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { Activity, Building2, ChartNoAxesCombined, ChevronDown, FileSpreadsheet, HandCoins, Landmark, LogOut, Menu, Settings, ShieldCheck, Users, X } from "lucide-react";
import { useAuth } from "../auth/AuthProvider";

const navigation = [
  { to: "/", label: "Visão executiva", icon: ChartNoAxesCombined },
  { to: "/municipios", label: "Municípios", icon: Landmark },
  { to: "/orgaos", label: "Órgãos", icon: Building2 },
  { to: "/convenios", label: "Convênios", icon: HandCoins },
  { to: "/repasses", label: "Repasses", icon: Activity },
  { to: "/emendas", label: "Emendas", icon: FileSpreadsheet },
  { to: "/importacoes", label: "Importações", icon: FileSpreadsheet },
  { to: "/relatorios", label: "Relatórios", icon: ChartNoAxesCombined }
];

export function AppLayout() {
  const [open, setOpen] = useState(false); const { user, logout } = useAuth(); const location = useLocation();
  const adminNavigation = user?.role.code === "ADMIN" ? [
    { to: "/usuarios", label: "Usuários", icon: Users },
    { to: "/auditoria", label: "Auditoria", icon: ShieldCheck }
  ] : [];
  return <div className="app-shell">
    <button className="mobile-menu" aria-label="Abrir menu" onClick={() => setOpen(true)}><Menu /></button>
    {open && <button className="sidebar-scrim" aria-label="Fechar menu" onClick={() => setOpen(false)} />}
    <aside className={`sidebar ${open ? "open" : ""}`}>
      <div className="brand"><div className="brand-mark"><Landmark /></div><div><strong>MunicipalData</strong><span>Gestão financeira</span></div><button className="sidebar-close" onClick={() => setOpen(false)} aria-label="Fechar menu"><X /></button></div>
      <nav aria-label="Navegação principal">
        <p className="nav-section">Operação</p>
        {[...navigation, ...adminNavigation].map(item => <NavLink key={item.to} to={item.to} end={item.to === "/"} onClick={() => setOpen(false)}><item.icon /><span>{item.label}</span></NavLink>)}
        <p className="nav-section">Sistema</p>
        <NavLink to="/configuracoes" onClick={() => setOpen(false)}><Settings /><span>Configurações</span></NavLink>
      </nav>
      <div className="sidebar-foot"><div className="data-notice"><ShieldCheck /><span>Ambiente demonstrativo<br /><small>Dados financeiros sintéticos</small></span></div></div>
    </aside>
    <main className="main-area">
      <div className="topbar"><div><span className="breadcrumb">{location.pathname === "/" ? "Início" : location.pathname.split("/")[1]}</span></div><div className="user-menu"><div className="avatar">{user?.full_name.split(" ").map(part => part[0]).slice(0, 2).join("")}</div><div><strong>{user?.full_name}</strong><span>{user?.role.name}</span></div><ChevronDown /><button className="logout-button" aria-label="Sair" title="Sair" onClick={() => void logout()}><LogOut /></button></div></div>
      <div className="content"><Outlet /></div>
    </main>
  </div>;
}
