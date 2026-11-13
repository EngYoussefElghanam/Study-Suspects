"use client";

import { useState, type FormEvent } from "react";
import { Upload, FileText, LoaderCircle, ArrowRight } from "lucide-react";
import styles from "@/app/(workspace)/login/login.module.css"; // Reusing the exact design system

export function DocumentUploader() {
    const [mode, setMode] = useState<"file" | "text">("file");
    const [title, setTitle] = useState("");
    const [file, setFile] = useState<File | null>(null);
    const [rawText, setRawText] = useState("");

    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState("");
    const [isError, setIsError] = useState(false);

    async function handleUpload(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();
        if (loading) return;

        setLoading(true);
        setMessage("");
        setIsError(false);

        const formData = new FormData();
        formData.append("title", title);

        if (mode === "file" && file) {
            formData.append("file", file);
        } else if (mode === "text" && rawText.trim()) {
            formData.append("raw_text", rawText);
        } else {
            setMessage("Please provide a file or text.");
            setIsError(true);
            setLoading(false);
            return;
        }

        try {
            // Extract the Supabase JWT from cookies
            const tokenMatch = document.cookie.match(/sb-[a-z0-9]+-auth-token=([^;]+)/);
            let token = "";
            if (tokenMatch) {
                const sessionData = JSON.parse(decodeURIComponent(tokenMatch[1]));
                token = sessionData.access_token || "";
            }

            const res = await fetch("http://localhost:8000/api/documents/upload", {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` },
                body: formData
            });

            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.detail?.message || "Upload failed");
            }

            setMessage("Lecture processed successfully! Concepts are ready for review.");
            setTitle("");
            setFile(null);
            setRawText("");
        } catch (err: unknown) {
            setMessage(
                err instanceof Error
                    ? err.message
                    : "Can’t reach the server. Try again."
            );
            setIsError(true);
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className={styles.authCard}>
            <h2 className={styles.cardTitle}>New Investigation</h2>
            <p className={styles.cardSub}>Upload a lecture PDF or paste your notes to extract concepts.</p>

            <div className="flex gap-2 mb-6">
                <button
                    type="button"
                    onClick={() => setMode("file")}
                    className={mode === "file" ? styles.primaryButton : styles.secondaryButton}
                    style={{ minHeight: '40px', marginTop: 0 }}
                >
                    <Upload size={16} /> PDF File
                </button>
                <button
                    type="button"
                    onClick={() => setMode("text")}
                    className={mode === "text" ? styles.primaryButton : styles.secondaryButton}
                    style={{ minHeight: '40px', marginTop: 0 }}
                >
                    <FileText size={16} /> Raw Text
                </button>
            </div>

            <form className={styles.form} onSubmit={handleUpload} aria-busy={loading}>
                <div className={styles.field}>
                    <label htmlFor="doc-title">Document Title</label>
                    <input
                        id="doc-title"
                        type="text"
                        required
                        placeholder="e.g., Week 4: TCP Handshake"
                        value={title}
                        disabled={loading}
                        onChange={(e) => setTitle(e.target.value)}
                    />
                </div>

                {mode === "file" ? (
                    <div className={styles.field}>
                        <label htmlFor="doc-file">Lecture PDF</label>
                        <input
                            id="doc-file"
                            type="file"
                            accept="application/pdf"
                            required
                            disabled={loading}
                            onChange={(e) => setFile(e.target.files?.[0] || null)}
                            style={{ paddingTop: '10px' }}
                        />
                    </div>
                ) : (
                    <div className={styles.field}>
                        <label htmlFor="doc-text">Lecture Notes</label>
                        <textarea
                            id="doc-text"
                            required
                            placeholder="Paste your lecture notes here (minimum 80 characters)..."
                            value={rawText}
                            disabled={loading}
                            onChange={(e) => setRawText(e.target.value)}
                            style={{
                                width: '100%', minHeight: '120px', padding: '12px 14px',
                                border: '1.5px solid var(--line)', borderRadius: '8px',
                                background: '#fbfcfe', color: 'var(--ink)', fontSize: '16px',
                                resize: 'vertical'
                            }}
                        />
                    </div>
                )}

                <button type="submit" className={styles.primaryButton} disabled={loading}>
                    <span>{loading ? "Processing..." : "Extract Concepts"}</span>
                    {loading ? (
                        <LoaderCircle size={18} className={styles.spin} aria-hidden="true" />
                    ) : (
                        <ArrowRight size={18} aria-hidden="true" />
                    )}
                </button>
            </form>

            {message && (
                <p className={`${styles.feedback} ${isError ? styles.feedbackError : styles.feedbackSuccess}`}>
                    {message}
                </p>
            )}
        </div>
    );
}