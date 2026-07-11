import { NavLink, Outlet } from "react-router-dom";

const navItems = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/documents", label: "Documents" },
  { to: "/query", label: "Query" },
  { to: "/index", label: "Index Status" },
];

export default function Layout() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">◈</span>
          <div>
            <h1>Doc RAG</h1>
            <p>TF-IDF Retrieval Engine</p>
          </div>
        </div>
        <nav>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <footer className="sidebar-footer">
          <span>No external API keys</span>
          <span>Portfolio Project</span>
        </footer>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}
