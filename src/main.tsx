import { createRoot } from "react-dom/client";
import { AuthProvider } from "react-oidc-context";
import { iam } from "./auth/iam";
import { rememberSignInRole } from "./auth/signInRole";
import { Session } from "./auth/Session";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  iam ? (
    <AuthProvider userManager={iam} onSigninCallback={user => {
      rememberSignInRole(user?.state);
      const from = (user?.state as { from?: string })?.from;
      const path = from && /^\/(?![/\\])/.test(from) ? from : "/home";
      window.history.replaceState(null, "", path);
    }}>
      <Session />
    </AuthProvider>
  ) : <p role="alert">Choreo login needs VITE_IAM_AUTHORITY, VITE_IAM_CLIENT_ID and VITE_IAM_AUDIENCE in .env.local.</p>
);
