import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { Amplify } from "aws-amplify";
import { confirmResetPassword, confirmSignIn, fetchAuthSession, getCurrentUser, resetPassword, signIn, signOut } from "aws-amplify/auth";

const enabled = import.meta.env.VITE_AUTH_ENABLED === "true";
const poolId = import.meta.env.VITE_COGNITO_USER_POOL_ID;
const clientId = import.meta.env.VITE_COGNITO_CLIENT_ID;
const region = import.meta.env.VITE_COGNITO_REGION;
if (enabled && poolId && clientId) {
  Amplify.configure({ Auth: { Cognito: { userPoolId: poolId, userPoolClientId: clientId } } });
}

const AuthContext = createContext({ enabled, signOut: async () => {} });
export const useAuth = () => useContext(AuthContext);

export async function apiFetch(input, options = {}) {
  const headers = new Headers(options.headers || {});
  if (enabled) {
    const session = await fetchAuthSession();
    const token = session.tokens?.accessToken?.toString();
    if (!token) throw new Error("Your session has expired. Please sign in again.");
    headers.set("Authorization", `Bearer ${token}`);
  }
  return fetch(input, { ...options, headers });
}

function SignInScreen() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [needsNewPassword, setNeedsNewPassword] = useState(false);
  const [resetMode, setResetMode] = useState("");
  const [confirmationCode, setConfirmationCode] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError(""); setBusy(true);
    try {
      if (resetMode === "request") {
        const result = await resetPassword({ username: email.trim() });
        if (result.nextStep?.resetPasswordStep === "CONFIRM_RESET_PASSWORD_WITH_CODE") {
          setResetMode("confirm");
          setNotice("A password reset code was sent to your registered email.");
        } else setError("Password reset could not be started. Contact your apartment administrator.");
      } else if (resetMode === "confirm") {
        await confirmResetPassword({ username: email.trim(), confirmationCode, newPassword });
        setResetMode(""); setNewPassword(""); setPassword("");
        setNotice("Password updated. Sign in with your new password.");
      } else if (needsNewPassword) {
        const result = await confirmSignIn({ challengeResponse: newPassword });
        if (result.isSignedIn) window.location.reload();
        else setError("The account requires an additional sign-in step. Contact your apartment administrator.");
      } else {
        const result = await signIn({ username: email.trim(), password });
        if (result.isSignedIn) window.location.reload();
        else if (result.nextStep?.signInStep === "CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED") setNeedsNewPassword(true);
        else setError("The account requires an additional sign-in step. Contact your apartment administrator.");
      }
    } catch (signInError) { setError(signInError.message || "Could not sign in. Check your email and password."); }
    finally { setBusy(false); }
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-50 px-4 py-8">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-6"><p className="text-sm font-semibold text-blue-700">APARTMENT DESK</p><h1 className="mt-2 text-2xl font-bold text-slate-900">{needsNewPassword ? "Set a new password" : resetMode ? "Reset your password" : "Apartment sign in"}</h1><p className="mt-2 text-sm text-slate-600">{resetMode ? "Use the email registered with your apartment account." : "Use the email and temporary password sent with your apartment invitation."}</p></div>
        {!needsNewPassword && <><label className="mb-1 block text-sm font-medium" htmlFor="signin-email">Email</label><input id="signin-email" autoComplete="username" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} className="mb-4 h-11 w-full rounded-lg border border-slate-300 px-3" />{!resetMode && <><label className="mb-1 block text-sm font-medium" htmlFor="signin-password">Password</label><input id="signin-password" autoComplete="current-password" type="password" required value={password} onChange={(event) => setPassword(event.target.value)} className="h-11 w-full rounded-lg border border-slate-300 px-3" /></>}</>}
        {(needsNewPassword || resetMode === "confirm") && <><label className="mb-1 block text-sm font-medium" htmlFor="new-password">New password</label><input id="new-password" autoComplete="new-password" type="password" minLength={12} required value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className="h-11 w-full rounded-lg border border-slate-300 px-3" /><p className="mt-2 text-xs text-slate-500">Use at least 12 characters, including uppercase, lowercase, a number, and a symbol.</p></>}
        {resetMode === "confirm" && <><label className="mb-1 mt-4 block text-sm font-medium" htmlFor="reset-code">Email code</label><input id="reset-code" inputMode="numeric" autoComplete="one-time-code" required value={confirmationCode} onChange={(event) => setConfirmationCode(event.target.value)} className="h-11 w-full rounded-lg border border-slate-300 px-3" /></>}
        {notice && <p role="status" className="mt-4 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{notice}</p>}
        {error && <p role="alert" className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        {!needsNewPassword && !resetMode && <button type="button" className="mt-3 w-full text-sm font-medium text-blue-700" onClick={() => { setNotice(""); setError(""); setResetMode("request"); }}>Forgot password?</button>}
        {(resetMode || needsNewPassword) && <button type="button" className="mt-3 w-full text-sm font-medium text-blue-700" onClick={() => { setResetMode(""); setNeedsNewPassword(false); setNotice(""); setError(""); }}>Back to sign in</button>}
        <button disabled={busy} className="mt-6 h-11 w-full rounded-lg bg-blue-700 font-semibold text-white hover:bg-blue-800 disabled:opacity-60">{busy ? "Please wait…" : resetMode === "request" ? "Send reset code" : resetMode === "confirm" ? "Update password" : needsNewPassword ? "Set password" : "Sign in"}</button>
      </form>
    </main>
  );
}

export function AuthGate({ children }) {
  const [ready, setReady] = useState(!enabled);
  const [authenticated, setAuthenticated] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    if (!poolId || !clientId || !region) { setReady(true); return; }
    getCurrentUser().then(() => setAuthenticated(true)).catch(() => setAuthenticated(false)).finally(() => setReady(true));
  }, []);
  const context = useMemo(() => ({ enabled, signOut: async () => { if (enabled) await signOut(); } }), []);
  if (!ready) return <div className="grid min-h-screen place-items-center text-sm text-slate-500">Checking sign-in…</div>;
  if (enabled && (!poolId || !clientId || !region)) return <div role="alert" className="m-8 rounded-xl bg-rose-50 p-5 text-rose-800">Cognito settings are missing from this frontend build.</div>;
  return <AuthContext.Provider value={context}>{enabled && !authenticated ? <SignInScreen /> : children}</AuthContext.Provider>;
}
