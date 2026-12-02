// The frame around every page: header, the page itself, and the footer.
// Navigation is in the header on wide screens and in a bottom tab bar on phones,
// where it is within reach of a thumb.

import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import ErrorBoundary from "./ErrorBoundary";
import Icon from "./Icon";

const TABS = [
  { to: "/", label: "Home", icon: "home", end: true },
  { to: "/learn", label: "Learn", icon: "book", end: false },
  { to: "/tutor", label: "Tutor", icon: "chat", end: false },
  { to: "/expenses", label: "Expenses", icon: "wallet", end: false },
] as const;

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className={`app ${user ? "has-tabbar" : ""}`}>
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <header className="header">
        <div className="header-inner">
          <Link to="/" className="brand" aria-label="Mintly home">
            <span className="brand-mark" aria-hidden="true">₹</span>
            Mintly
          </Link>

          {user && (
            <>
              <nav className="nav" aria-label="Main">
                {TABS.map((tab) => (
                  <NavLink key={tab.to} to={tab.to} end={tab.end}>
                    {tab.label === "Home" ? "Dashboard" : tab.label}
                  </NavLink>
                ))}
                {user.is_admin && <NavLink to="/admin/tutor-log">Tutor log</NavLink>}
              </nav>
              <div className="header-user">
                <span className="header-name">{user.name}</span>
                <button type="button" className="btn btn-quiet" onClick={handleLogout}>
                  <Icon name="logout" size={18} />
                  Log out
                </button>
              </div>
            </>
          )}
        </div>
      </header>

      <main className="main" id="main">
        <ErrorBoundary>
          <Outlet />
        </ErrorBoundary>
      </main>

      {/* Shown on every page, logged in or not. */}
      <footer className="footer">Mintly · Education only, not financial advice</footer>

      {user && (
        <nav className="tabbar" aria-label="Main, mobile">
          {TABS.map((tab) => (
            <NavLink key={tab.to} to={tab.to} end={tab.end}>
              <Icon name={tab.icon} size={22} />
              {tab.label}
            </NavLink>
          ))}
          {user.is_admin && (
            <NavLink to="/admin/tutor-log">
              <Icon name="list" size={22} />
              Log
            </NavLink>
          )}
        </nav>
      )}
    </div>
  );
}
