import { useEffect } from "react";
import { useAuth } from "react-oidc-context";
import App from "../App";

export function Session() {
  const { events, removeUser, isLoading, activeNavigator, error } = useAuth();
  useEffect(() => events.addAccessTokenExpired(() => void removeUser()), [events, removeUser]);
  if (isLoading || activeNavigator) return <p role="status">Connecting to Choreo…</p>;
  if (error) return <p role="alert">Sign-in failed. <a href="/">Return to login</a></p>;
  return <App />;
}
