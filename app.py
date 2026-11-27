import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def get_backend_python() -> Path:
    """Return the backend virtual environment's platform-specific interpreter."""
    venv_dir = BACKEND_DIR / ".venv"
    candidates = (
        [venv_dir / "Scripts" / "python.exe", venv_dir / "bin" / "python.exe", venv_dir / "bin" / "python"]
        if os.name == "nt"
        else [venv_dir / "bin" / "python", venv_dir / "Scripts" / "python.exe"]
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def get_node_path() -> str:
    """Use the active NVM LTS version when available, otherwise use PATH."""
    nvm_script = Path.home() / ".nvm" / "nvm.sh"
    if os.name != "nt" and nvm_script.is_file():
        nvm_command = (
            'export NVM_DIR="$HOME/.nvm" && '
            'source "$NVM_DIR/nvm.sh" && '
            'nvm use --lts >/dev/null && '
            "command -v node"
        )
        result = subprocess.run(
            [
                "bash",
                "-c",
                nvm_command,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        node_path = result.stdout.strip()
        if result.returncode == 0 and node_path:
            return node_path

    node_path = shutil.which("node")
    if node_path is None:
        raise RuntimeError("Node.js was not found. Install Node.js and add it to PATH.")
    return node_path


def stop_processes(processes: list[subprocess.Popen[bytes]]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()

    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main() -> None:
    backend_python = get_backend_python()
    next_cli = FRONTEND_DIR / "node_modules" / "next" / "dist" / "bin" / "next"

    if not backend_python.is_file():
        raise RuntimeError(
            f"Backend virtual environment was not found at {backend_python}. "
            "Create it and install backend dependencies first."
        )
    if not next_cli.is_file():
        raise RuntimeError(
            f"Next.js CLI was not found at {next_cli}. Run npm install in frontend first."
        )

    node_path = get_node_path()
    print(f"Using Node.js: {node_path}", flush=True)

    processes: list[subprocess.Popen[bytes]] = []
    exit_code = 0

    try:
        print("Starting Backend...", flush=True)
        backend = subprocess.Popen(
            [
                str(backend_python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--reload",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=BACKEND_DIR,
        )
        processes.append(backend)

        print("Starting Frontend...", flush=True)
        frontend = subprocess.Popen(
            [node_path, str(next_cli), "dev"],
            cwd=FRONTEND_DIR,
        )
        processes.append(frontend)

        print("\nApplication is starting!")
        print("Backend:      http://localhost:8000")
        print("Backend Docs: http://localhost:8000/docs")
        print("Frontend:     http://localhost:3000")
        print("\nPress CTRL+C to stop everything.\n")

        while True:
            for name, process in (("Backend", backend), ("Frontend", frontend)):
                process_exit_code = process.poll()
                if process_exit_code is not None:
                    print(
                        f"{name} stopped unexpectedly with exit code "
                        f"{process_exit_code}.",
                        flush=True,
                    )
                    exit_code = process_exit_code or 1
                    break
            else:
                time.sleep(0.5)
                continue
            break
    except KeyboardInterrupt:
        print("\nStopping application...", flush=True)
    finally:
        stop_processes(processes)
        print("Application stopped.", flush=True)

    if exit_code:
        raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
