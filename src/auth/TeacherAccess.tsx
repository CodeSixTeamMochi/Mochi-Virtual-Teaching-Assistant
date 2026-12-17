import { useEffect, useState } from "react";
import { requestedSignInRole } from "./signInRole";
import { useLogout } from "./useLogout";
import { useAuth } from "react-oidc-context";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { apiFetch, TeacherAccessDenied } from "./iam";

export function TeacherAccess() {
  const auth = useAuth();
  const location = useLocation();
  return auth.isAuthenticated
    ? <AccountCheck key={auth.user?.profile.sub} />
    : <Navigate to="/" replace state={{ from: location.pathname + location.search + location.hash }} />;
}

function AccountCheck() {
  const logout = useLogout();
  const requested = requestedSignInRole();
  const [readOnly, setReadOnly] = useState<boolean>();
  const [access, setAccess] = useState("checking");

  useEffect(() => {
    const controller = new AbortController();
    apiFetch("/api/auth/me", { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error("Profile unavailable");
        const account = await response.json();
        if (controller.signal.aborted) return;
        setReadOnly(account?.read_only);
        setAccess(requested && account?.role === requested ? "approved" : "mismatch");
      })
      .catch(error => {
        if (!controller.signal.aborted) {
          setAccess(error instanceof TeacherAccessDenied ? "denied" : "unavailable");
        }
      });
    return () => controller.abort();
  }, [requested]);

  if (access === "approved") return (
    <>
      {readOnly && <div role="status" className="bg-sky-950 px-3 py-1 text-center text-sm text-white">
        Neon preview · Read only · Changes cannot be saved
      </div>}
      <Outlet context={{ readOnly: readOnly === true, neon: typeof readOnly === "boolean" }} />
    </>
  );
  if (access === "mismatch" || access === "denied") {
    return (
      <main className="min-h-screen grid place-items-center bg-sky-50 px-6">
        <section role="alert" className="max-w-md rounded-3xl bg-white p-8 text-center shadow-lg">
          <h1 className="text-2xl font-bold">Access denied</h1>
          <p className="my-5 text-slate-600">
            {requested === "admin"
              ? "Admin sign in is reserved for administrators. For a Teacher account, sign out and choose Sign in."
              : requested === "teacher"
              ? "This sign-in option is for teachers. For an Admin account, sign out and choose Admin sign in."
              : "Please sign out and choose the sign-in option for your account."}
          </p>
          <button className="rounded-full bg-sky-800 px-6 py-3 font-semibold text-white hover:bg-sky-900" onClick={logout}>
            Sign out
          </button>
        </section>
      </main>
    );
  }
  return (
    <main className="min-h-screen grid place-content-center gap-4 text-center">
      <p role="status">{access === "checking" ? "Checking account access…"
        : "Could not check account access. Please try again."}</p>
      {access === "unavailable" && <button onClick={() => window.location.reload()}>Retry</button>}
      <button className="text-primary" onClick={logout}>Sign out</button>
    </main>
  );
}
