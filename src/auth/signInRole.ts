// OIDC returns custom state on the callback but omits it from the stored user.
// Keep the chosen entrance in this tab. Only the API can grant a role.
export type SignInRole = "teacher" | "admin";
const key = "mochi.signInRole";

export function rememberSignInRole(state: unknown) {
  const role = (state as { requestedRole?: unknown } | undefined)?.requestedRole;
  if (role === "teacher" || role === "admin") sessionStorage.setItem(key, role);
  else sessionStorage.removeItem(key);
}

export function requestedSignInRole(): SignInRole | null {
  const role = sessionStorage.getItem(key);
  return role === "teacher" || role === "admin" ? role : null;
}
