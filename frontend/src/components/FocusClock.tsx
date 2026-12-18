"use client";
import { useEffect, useRef, useState } from "react";
import { Timer, Pause, Play, RotateCcw, X } from "lucide-react";

const clockKey = "study-suspects-clock";
const initial = { minutes: 15, left: 900, until: 0 };
const remaining = (clock: typeof initial) =>
  clock.until ? Math.max(0, Math.ceil((clock.until - Date.now()) / 1000)) : clock.left;

export function FocusClock() {
  const [clock, setClock] = useState(initial);
  const [loaded, setLoaded] = useState(false);
  const panel = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem(clockKey) || "null");
      if (
        saved &&
        [5, 15, 25].includes(saved.minutes) &&
        Number.isFinite(saved.left) &&
        Number.isFinite(saved.until)
      )
        setClock({ ...saved, left: remaining(saved) });
    } catch {
      /* Continue without storage. */
    }
    setLoaded(true);
  }, []);
  useEffect(() => {
    if (!loaded) return;
    // An absolute end time survives reloads without writing to storage on every tick.
    try {
      const value = JSON.stringify(clock.until ? { ...clock, left: 0 } : clock);
      if (sessionStorage.getItem(clockKey) !== value) sessionStorage.setItem(clockKey, value);
    } catch {
      /* Tab memory is sufficient. */
    }
  }, [clock, loaded]);
  useEffect(() => {
    if (!clock.until) return;
    const tick = () =>
      setClock((old) => {
        const left = remaining(old);
        return left === old.left && left > 0 ? old : { ...old, left, until: left ? old.until : 0 };
      });
    const task = window.setInterval(tick, 500);
    document.addEventListener("visibilitychange", tick);
    return () => {
      clearInterval(task);
      document.removeEventListener("visibilitychange", tick);
    };
  }, [clock.until]);
  const { minutes, left, until } = clock;
  const time = [Math.floor(left / 60), left % 60].map((n) => String(n).padStart(2, "0")).join(":");
  const reset = (m: number) => setClock({ minutes: m, left: m * 60, until: 0 });
  return (
    <>
      <button
        className="clock-open"
        onClick={() => panel.current?.showModal()}
        aria-haspopup="dialog"
        aria-label={`Focus timer, ${time}`}
      >
        <Timer size={18} />
        <span aria-live="off">{!left ? "Done!" : until || left !== minutes * 60 ? time : "Focus"}</span>
      </button>
      <span className="sr-only" role="status">
        {!left && "Focus session complete. Time for a break."}
      </span>
      <dialog className="case-modal timer-modal" ref={panel} aria-labelledby="focus-label">
        <div className="bar-row">
          <h2 id="focus-label">Focus timer</h2>
          <button className="icon-btn" aria-label="Close timer" onClick={() => panel.current?.close()}>
            <X />
          </button>
        </div>
        <div className="timer-face">
          <svg viewBox="0 0 120 120" aria-hidden="true">
            <circle cx="60" cy="60" r="54" />
            <circle
              cx="60"
              cy="60"
              r="54"
              pathLength="1"
              strokeDasharray="1"
              strokeDashoffset={1 - left / (minutes * 60)}
            />
          </svg>
          <strong role="timer">{time}</strong>
        </div>
        <p>
          {!left
            ? "Nice work. Take a stretch break!"
            : until
              ? "Close this window to study. The timer will keep running."
              : "Choose a session. The timer stays with you in this tab."}
        </p>
        <div className="timer-options">
          {[5, 15, 25].map((m) => (
            <button key={m} disabled={!!until} aria-pressed={minutes === m} onClick={() => reset(m)}>
              {m} min
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <button
            className="action flex-1"
            onClick={() =>
              setClock(
                until
                  ? { ...clock, left: remaining(clock), until: 0 }
                  : {
                      ...clock,
                      left: left || minutes * 60,
                      until: Date.now() + (left || minutes * 60) * 1000,
                    },
              )
            }
          >
            {until ? <Pause size={16} /> : <Play size={16} />}
            {until ? "Pause" : !left ? "Start again" : left === minutes * 60 ? "Start focus" : "Resume"}
          </button>
          <button className="secondary" onClick={() => reset(minutes)}>
            <RotateCcw size={16} />
            Reset
          </button>
        </div>
      </dialog>
    </>
  );
}
