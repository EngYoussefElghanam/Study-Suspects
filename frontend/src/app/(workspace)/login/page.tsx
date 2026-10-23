
"use client";

import { useEffect, useState, type FormEvent } from "react";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
    const [supabase] = useState(createClient);

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [userEmail, setUserEmail] = useState<string | null>(null);

    const [checking, setChecking] = useState(true);
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState("");

    // Check for an existing session and listen for auth changes.
    useEffect(() => {
        let active = true;

        void supabase.auth.getUser().then(({ data }) => {
            if (active) {
                setUserEmail(data.user?.email ?? null);
                setChecking(false);
            }
        });

        const {
            data: { subscription },
        } = supabase.auth.onAuthStateChange((_event, session) => {
            if (active) {
                setUserEmail(session?.user.email ?? null);
            }
        });

        return () => {
            active = false;
            subscription.unsubscribe();
        };
    }, [supabase]);

    async function handleLogin(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        setLoading(true);
        setMessage("");

        const { error } = await supabase.auth.signInWithPassword({
            email,
            password,
        });

        if (error) {
            setMessage(error.message);
        } else {
            setMessage("Login successful!");
            setPassword("");
        }

        setLoading(false);
    }

    async function handleLogout() {
        setLoading(true);
        setMessage("");

        const { error } = await supabase.auth.signOut();

        setMessage(error ? error.message : "Signed out.");
        setLoading(false);
    }

    if (checking) {
        return <main className="p-8">Checking your session...</main>;
    }

    return (
        <main className="mx-auto max-w-md px-5 py-16">
            <div className="panel space-y-6">
                <div>
                    <p className="text-sm font-bold text-blue-600">
                        STUDY SUSPECTS
                    </p>

                    <h1 className="mt-2 text-2xl font-bold">
                        {userEmail ? "Your Account" : "Welcome Back"}
                    </h1>
                </div>

                {userEmail ? (
                    <div className="space-y-4">
                        <p>
                            Signed in as <strong>{userEmail}</strong>
                        </p>

                        <button
                            type="button"
                            className="secondary"
                            disabled={loading}
                            onClick={handleLogout}
                        >
                            {loading ? "Signing out..." : "Sign out"}
                        </button>
                    </div>
                ) : (
                    <form onSubmit={handleLogin} className="space-y-4">
                        <label className="block space-y-1">
                            <span className="font-medium">Email</span>
                            <input
                                className="input"
                                type="email"
                                autoComplete="email"
                                required
                                value={email}
                                onChange={(event) => setEmail(event.target.value)}
                            />
                        </label>

                        <label className="block space-y-1">
                            <span className="font-medium">Password</span>
                            <input
                                className="input"
                                type="password"
                                autoComplete="current-password"
                                required
                                value={password}
                                onChange={(event) => setPassword(event.target.value)}
                            />
                        </label>

                        <button className="action w-full" disabled={loading}>
                            {loading ? "Signing in..." : "Sign in"}
                        </button>
                    </form>
                )}

                <p role="status" aria-live="polite" className="text-sm">
                    {message}
                </p>
            </div>
        </main>
    );
}
