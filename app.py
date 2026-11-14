
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

backend_dir = ROOT / "backend"
frontend_dir = ROOT / "frontend"

backend_python = backend_dir / ".venv" / "bin" / "python"
next_cli = frontend_dir / "node_modules" / "next" / "dist" / "bin" / "next"

processes = []


def get_node_path():
    """Load NVM and retrieve the active Linux Node.js path."""

    result = subprocess.run(
        [
            "bash",
            "-c",
            'export NVM_DIR="$HOME/.nvm" && '
            'source "$NVM_DIR/nvm.sh" && '
            'nvm use --lts >/dev/null && '
            'command -v node'
        ],
        capture_output=True,
        text=True,
        check=True
    )

    node_path = result.stdout.strip()

    if not node_path:
        raise RuntimeError("Could not find Linux Node.js.")

    return node_path


# Validate requirements
if not backend_python.exists():
    raise RuntimeError("Backend virtual environment was not found.")

if not next_cli.exists():
    raise RuntimeError("Next.js CLI was not found. Run npm install first.")

node_path = get_node_path()

print(f"Using Node.js: {node_path}")


try:
    # Start Backend
    print("Starting Backend...")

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
            "8000"
        ],
        cwd=backend_dir
    )

    processes.append(backend)

    # Start Frontend
    print("Starting Frontend...")

    frontend = subprocess.Popen(
        [
            node_path,
            str(next_cli),
            "dev"
        ],
        cwd=frontend_dir
    )

    processes.append(frontend)

    print("\nApplication is starting!")
    print("Backend:      http://localhost:8000")
    print("Backend Docs: http://localhost:8000/docs")
    print("Frontend:     http://localhost:3000")
    print("\nPress CTRL+C to stop everything.\n")

    # Monitor processes
    while all(process.poll() is None for process in processes):
        time.sleep(0.5)

finally:
    print("\nStopping application...")

    for process in processes:
        if process.poll() is None:
            process.terminate()

    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    print("Application stopped.")
