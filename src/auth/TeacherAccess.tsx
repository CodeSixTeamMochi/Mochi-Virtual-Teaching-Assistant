import { useEffect, useState } from "react";
import { useLogout } from "./useLogout";
import { useAuth } from "react-oidc-context";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { apiFetch, TeacherAccessDenied } from "./iam";

export function TeacherAccess() {
  const auth = useAuth();
  const logout = useLogout();
  const location = useLocation();
  const [access, setAccess] = useState("checking");

  useEffect(() => {
    if (!auth.isAuthenticated) return;
    const controller = new AbortController();
    apiFetch("/api/auth/me", { signal: controller.signal })
      .then(response => setAccess(response.ok ? "approved" : "unavailable"))
      .catch(error => {
        if (!controller.signal.aborted) {
          setAccess(error instanceof TeacherAccessDenied ? "denied" : "unavailable");
        }
      });
    return () => controller.abort();
  }, [auth.isAuthenticated]);

  if (!auth.isAuthenticated) {
    return <Navigate to="/" replace state={{ from: location.pathname + location.search + location.hash }} />;
  }
  if (access === "approved") return <Outlet />;
  return (
    <main className="min-h-screen grid place-content-center gap-4 text-center">
      <p role="status">{access === "checking" ? "Checking teacher access…"
        : access === "denied" ? "Access denied. Ask your administrator to approve your teacher account."
        : "Could not check teacher access. Please try again."}</p>
      {access === "unavailable" && <button onClick={() => window.location.reload()}>Retry</button>}
      <button className="text-primary" onClick={logout}>Sign out</button>
    </main>
  );
}
