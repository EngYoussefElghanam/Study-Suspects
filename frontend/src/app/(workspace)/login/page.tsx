"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ArrowRight, Eye, EyeOff, LoaderCircle, LogOut } from "lucide-react";
import { Bricolage_Grotesque, Caveat, Instrument_Sans } from "next/font/google";
import { createClient } from "@/lib/supabase/client";
import styles from "./login.module.css";

const display = Bricolage_Grotesque({ subsets: ["latin"], variable: "--font-display" });
const body = Instrument_Sans({ subsets: ["latin"], variable: "--font-body" });
const note = Caveat({ subsets: ["latin"], variable: "--font-note" });

/**
 * Never show raw backend errors to the user. Supabase returns the same
 * "Invalid login credentials" for a wrong email and a wrong password, and we
 * keep it that way so the form can't be used to find out which emails exist.
 * "email_not_confirmed" is only returned after the password was correct, so
 * it is safe (and useful) to show.
 */
function friendlyAuthError(error: { code?: string; status?: number }): string {
    if (error.code === "email_not_confirmed") {
        return "Confirm your email first. Check your inbox for the link.";
    }
    if (error.status === 429 || error.code === "over_request_rate_limit") {
        return "Too many attempts. Wait a minute, then try again.";
    }
    return "Email or password is incorrect.";
}

export default function LoginPage() {
    const [supabase] = useState(() => (
        process.env.NEXT_PUBLIC_SUPABASE_URL &&
        (process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY)
    ) ? createClient() : null);
    const [register, setRegister] = useState(false);
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [userEmail, setUserEmail] = useState<string | null>(null);
    const [checking, setChecking] = useState(true);
    const [emailLoading, setLoading] = useState(false);
    const [googleLoading, setGoogleLoading] = useState(false);
    const loading = emailLoading || googleLoading;
    const [message, setMessage] = useState("");
    const [isError, setIsError] = useState(false);

    useEffect(() => {
        const url = new URL(window.location.href);
        const authError = url.searchParams.get("auth_error");
        if (authError) {
            setMessage(authError === "cancelled"
                ? "Google sign-in was cancelled. You can try again or sign in with email."
                : "Google sign-in could not be completed. Please try again in this browser or use email.");
            setIsError(authError !== "cancelled");
            url.searchParams.delete("auth_error");
            window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
        }
        // A student returning via the browser Back button should be able to retry.
        const resetGoogle = (event: PageTransitionEvent) => {
            if (event.persisted) setGoogleLoading(false);
        };
        window.addEventListener("pageshow", resetGoogle);
        return () => window.removeEventListener("pageshow", resetGoogle);
    }, []);

    useEffect(() => {
        if (!supabase) {
            setChecking(false);
            setMessage("Supabase isn't configured. Add the Supabase URL and publishable key to frontend/.env.local.");
            setIsError(true);
            return;
        }
        let active = true;

        void supabase.auth
            .getUser()
            .then(({ data, error }) => {
                if (!active) return;
                setUserEmail(error ? null : (data.user?.email ?? null));
            })
            .catch(() => {
                if (active) setUserEmail(null);
            })
            .finally(() => {
                if (active) setChecking(false);
            });

        const {
            data: { subscription },
        } = supabase.auth.onAuthStateChange((_event, session) => {
            if (active) setUserEmail(session?.user.email ?? null);
        });

        return () => {
            active = false;
            subscription.unsubscribe();
        };
    }, [supabase]);

    async function handleLogin(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (loading || !supabase) return;

        setLoading(true);
        setMessage("");
        setIsError(false);

        try {
            if (register) {
                if (password.length < 8) {
                    setMessage("Use a password of at least 8 characters.");
                    setIsError(true);
                } else {
                    const { data, error } = await supabase.auth.signUp({ email: email.trim(), password });
                    if (error) {
                        setMessage("Couldn't create the account. Check your email and password or try again.");
                        setIsError(true);
                    } else {
                        setUserEmail(data.session?.user.email ?? null);
                        setPassword("");
                        setMessage(data.session ? "Account created. Welcome!" : "Check your email for a confirmation link, then sign in.");
                    }
                }
            } else {
                const { data, error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
                if (error) {
                    setMessage(friendlyAuthError(error));
                    setIsError(true);
                    setPassword("");
                } else {
                    setUserEmail(data.user?.email ?? email.trim());
                    setPassword("");
                    setMessage("Signed in. Welcome back.");
                }
            }
        } catch {
            setMessage("Can’t reach the server. Check your connection and try again.");
            setIsError(true);
        } finally {
            setLoading(false);
        }
    }

    async function handleGoogle() {
        if (loading || !supabase) return;
        setGoogleLoading(true);
        setMessage("");
        setIsError(false);
        try {
            const { data, error } = await supabase.auth.signInWithOAuth({
                provider: "google",
                options: {
                    redirectTo: `${window.location.origin}/auth/callback`,
                    queryParams: { prompt: "select_account" },
                    skipBrowserRedirect: true,
                },
            });
            if (error || !data.url) throw error ?? new Error("Missing OAuth URL");
            window.location.assign(data.url);
        } catch {
            setMessage("Google sign-in could not start. Try again or sign in with email. If this continues, check the Google provider settings.");
            setIsError(true);
            setGoogleLoading(false);
        }
    }

    async function handleLogout() {
        if (loading || !supabase) return;
        setLoading(true);
        setMessage("");
        setIsError(false);

        try {
            const { error } = await supabase.auth.signOut();
            if (error) {
                setMessage("Couldn’t sign out. Try again.");
                setIsError(true);
            } else {
                setUserEmail(null);
                setEmail("");
                setPassword("");
                setMessage("Signed out. Your next case will be here.");
            }
        } catch {
            setMessage("Couldn’t sign out. Try again.");
            setIsError(true);
        } finally {
            setLoading(false);
        }
    }

    return (
        <main className={`${styles.shell} ${display.variable} ${body.variable} ${note.variable}`}>
            <div className={styles.container}>

                <div className={styles.layout}>
                    <section className={styles.story} aria-label="About Study Suspects">
                        <h1 className={styles.headline}>
                            Anyone can memorize.
                            <br />
                            Can you investigate?
                        </h1>

                        <p className={styles.description}>
                            Two classmates explain the same idea. One of them is confidently wrong. You get three
                            questions to find out who, and why.
                        </p>

                        <div className={styles.sheet} role="group" aria-label="Example investigation">
                            <div className={styles.sheetTop}>
                                <span className={styles.caseTitle}>Case 001</span>
                                <span className={styles.caseTag}>Data structures</span>
                            </div>
                            <p className={styles.caseQuestion}>Which explanation holds up?</p>

                            <div className={styles.statements}>
                                <div className={styles.statement}>
                                    <span className={styles.suspectName}>Suspect A</span>
                                    <p>
                                        “A stack removes the{" "}
                                        <span className={styles.flaw}>
                                            first
                                            <svg
                                                className={styles.pen}
                                                viewBox="0 0 80 36"
                                                preserveAspectRatio="none"
                                                aria-hidden="true"
                                            >
                                                <path
                                                    pathLength={1}
                                                    d="M9 22 C4 8, 62 1, 74 13 C82 25, 28 36, 10 26 C3 20, 14 11, 30 8"
                                                />
                                            </svg>
                                        </span>{" "}
                                        item added.”
                                    </p>
                                </div>
                                <div className={styles.statement}>
                                    <span className={styles.suspectName}>Suspect B</span>
                                    <p>“A stack removes the most recent item.”</p>
                                </div>
                            </div>

                            <p className={styles.margin}>that’s a queue, not a stack!</p>
                        </div>

                        <ol className={styles.steps}>
                            <li>Read the clues</li>
                            <li>Question them</li>
                            <li>Circle the flaw</li>
                        </ol>
                    </section>

                    <section className={styles.authArea} aria-label="Sign in to Study Suspects">
                        <div className={styles.authCard}>
                            {checking ? (
                                <div className={styles.checking} role="status" aria-live="polite">
                                    <LoaderCircle className={styles.spin} size={24} aria-hidden="true" />
                                    <p>Checking your session…</p>
                                </div>
                            ) : userEmail ? (
                                <div className={styles.signedIn}>
                                    <h2 className={styles.cardTitle}>You’re signed in</h2>
                                    <p className={styles.cardSub}>Pick up where you left off.</p>

                                    <div className={styles.accountPanel}>
                                        <span>Signed in as</span>
                                        <strong>{userEmail}</strong>
                                    </div>

                                    <Link className={styles.primaryButton} href="/">
                                        <span>Open your workspace</span>
                                        <ArrowRight size={18} aria-hidden="true" />
                                    </Link>
                                    <button
                                        type="button"
                                        className={styles.secondaryButton}
                                        disabled={loading}
                                        onClick={handleLogout}
                                    >
                                        {loading ? (
                                            <LoaderCircle className={styles.spin} size={16} aria-hidden="true" />
                                        ) : (
                                            <LogOut size={16} aria-hidden="true" />
                                        )}
                                        {loading ? "Signing out…" : "Sign out"}
                                    </button>
                                </div>
                            ) : (
                                <>
                                    <h2 className={styles.cardTitle}>{register ? "Create account" : "Sign in"}</h2>
                                    <p className={styles.cardSub}>{register ? "Sign up with email or use Google." : "Your next investigation is waiting."}</p>

                                    <form className={styles.form} onSubmit={handleLogin} aria-busy={loading}>
                                        <div className={styles.field}>
                                            <label htmlFor="study-email">Email</label>
                                            <input
                                                id="study-email"
                                                type="email"
                                                autoComplete="email"
                                                autoCapitalize="none"
                                                spellCheck={false}
                                                placeholder="you@example.com"
                                                required
                                                value={email}
                                                disabled={loading}
                                                aria-invalid={isError}
                                                aria-describedby={message ? "auth-feedback" : undefined}
                                                onChange={(e) => setEmail(e.target.value)}
                                            />
                                        </div>

                                        <div className={styles.field}>
                                            <label htmlFor="study-password">Password</label>
                                            <div className={styles.passwordWrap}>
                                                <input
                                                    id="study-password"
                                                    type={showPassword ? "text" : "password"}
                                                    autoComplete={register ? "new-password" : "current-password"}
                                                    required
                                                    value={password}
                                                    disabled={loading}
                                                    aria-invalid={isError}
                                                    aria-describedby={message ? "auth-feedback" : undefined}
                                                    onChange={(e) => setPassword(e.target.value)}
                                                />
                                                <button
                                                    type="button"
                                                    className={styles.visibilityButton}
                                                    onClick={() => setShowPassword((current) => !current)}
                                                    aria-label={showPassword ? "Hide password" : "Show password"}
                                                    aria-pressed={showPassword}
                                                    disabled={loading}
                                                >
                                                    {showPassword ? (
                                                        <EyeOff size={18} aria-hidden="true" />
                                                    ) : (
                                                        <Eye size={18} aria-hidden="true" />
                                                    )}
                                                </button>
                                            </div>
                                        </div>

                                        <button type="submit" className={styles.primaryButton} disabled={loading}>
                                            <span>{emailLoading ? "Working…" : (register ? "Create account" : "Sign in")}</span>
                                            {emailLoading ? (
                                                <LoaderCircle size={18} className={styles.spin} aria-hidden="true" />
                                            ) : (
                                                <ArrowRight size={18} aria-hidden="true" />
                                            )}
                                        </button>
                                    </form>
                                    <div className={styles.authAlternatives}>
                                        <div className={styles.authDivider}><span>or</span></div>
                                        <button type="button" className={`${styles.secondaryButton} ${styles.googleButton}`} disabled={loading || !supabase} aria-busy={googleLoading} onClick={() => void handleGoogle()}>
                                            {googleLoading ? <LoaderCircle className={styles.spin} size={18} aria-hidden="true" /> : (
                                                <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true" focusable="false">
                                                    <path fill="#4285F4" d="M43.61 24.46c0-1.36-.12-2.65-.34-3.92H24v7.43h11.04a9.44 9.44 0 0 1-4.09 6.19v5.14h6.62c3.87-3.56 6.04-8.8 6.04-14.84z"/>
                                                    <path fill="#34A853" d="M24 44c5.51 0 10.13-1.83 13.51-4.97l-6.62-5.14c-1.83 1.23-4.17 1.96-6.89 1.96-5.33 0-9.85-3.6-11.47-8.43H5.7v5.3A20 20 0 0 0 24 44z"/>
                                                    <path fill="#FBBC05" d="M12.53 27.42a12.02 12.02 0 0 1 0-6.84v-5.3H5.7a20 20 0 0 0 0 17.44l6.83-5.3z"/>
                                                    <path fill="#EA4335" d="M24 12.15c3 0 5.69 1.03 7.81 3.05l5.86-5.86A19.25 19.25 0 0 0 24 4 20 20 0 0 0 5.7 15.28l6.83 5.3c1.62-4.83 6.14-8.43 11.47-8.43z"/>
                                                </svg>
                                            )}
                                            {googleLoading ? "Opening Google…" : "Continue with Google"}
                                        </button>
                                        <button type="button" className={styles.accountSwitch} disabled={loading} onClick={() => { setRegister(v => !v); setMessage(""); setIsError(false); }}>
                                            {register ? "Already have an account? Sign in" : "New here? Create an account"}
                                        </button>
                                    </div>
                                </>
                            )}

                            {message && (
                                <p
                                    id="auth-feedback"
                                    className={`${styles.feedback} ${isError ? styles.feedbackError : styles.feedbackSuccess}`}
                                    role={isError ? "alert" : "status"}
                                >
                                    {message}
                                </p>
                            )}
                        </div>
                    </section>
                </div>

                <footer className={styles.footer}>
                    <span>© {new Date().getFullYear()} Study Suspects</span>
                    <span>Think deeper. Question everything.</span>
                </footer>
            </div>
        </main>
    );
}