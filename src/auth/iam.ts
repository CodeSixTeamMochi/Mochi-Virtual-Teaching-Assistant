import { UserManager, WebStorageStateStore } from "oidc-client-ts";

const { VITE_IAM_AUTHORITY, VITE_IAM_CLIENT_ID, VITE_IAM_METADATA_URL, VITE_IAM_AUDIENCE } = import.meta.env;

const apiOrigin = new URL(import.meta.env.VITE_FLASK_API_URL || "http://localhost:5000").origin;

const baseScope = (import.meta.env.VITE_IAM_SCOPE || "openid profile email mochi:access")
  .split(/\s+/).filter((scope: string) => scope && scope !== "mochi:admin").join(" ");
export const adminScope = baseScope + " mochi:admin";

export const iam = VITE_IAM_AUTHORITY && VITE_IAM_CLIENT_ID && VITE_IAM_AUDIENCE
  ? new UserManager({
      authority: VITE_IAM_AUTHORITY,
      metadataUrl: VITE_IAM_METADATA_URL || undefined,
      client_id: VITE_IAM_CLIENT_ID,
      redirect_uri: window.location.origin,
      post_logout_redirect_uri: window.location.origin,
      response_type: "code",
      disablePKCE: false,
      resource: VITE_IAM_AUDIENCE,
      extraTokenParams: { resource: VITE_IAM_AUDIENCE },
      scope: baseScope,
      userStore: new WebStorageStateStore({ store: window.sessionStorage }),
      automaticSilentRenew: false,
    })
  : null;

export class TeacherAccessDenied extends Error {}

export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const url = new URL(path, apiOrigin);
  if (url.origin !== apiOrigin || !url.pathname.startsWith("/api/")) {
    throw new Error("Invalid Mochi API destination");
  }
  const user = await iam?.getUser();
  if (!user?.access_token || user.expired) {
    await iam?.removeUser();
    throw new Error("Please sign in again");
  }
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${user.access_token}`);
  const response = await fetch(url, { ...options, headers, redirect: "error" });
  if (response.status === 401) {
    await iam.removeUser();
    throw new Error("Session expired");
  }
  if (response.status === 403) {
    throw new TeacherAccessDenied("Account access denied");
  }
  return response;
}
