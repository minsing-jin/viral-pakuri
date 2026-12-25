"""Host-side Docker sandbox orchestrator for isolated video download & Stage 1 CV measurement.

Security properties when Docker mode is active:
- Ephemeral container (`--rm`), read-only rootfs (`--read-only`), `/tmp` tmpfs only
- Drops all Linux capabilities (`--cap-drop=ALL`, `--security-opt=no-new-privileges`)
- Strict resource limits (`--memory=2g --cpus=2 --pids-limit=128`)
- Mounts ONLY the single output directory (`package_dir:/work/out`), zero access to host home or API keys
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from viral_pakuri.config import Settings, get_settings


class SandboxRunner:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def image(self) -> str:
        return self.settings.sandbox_image

    def docker_available(self) -> bool:
        if not shutil.which("docker"):
            return False
        try:
            r = subprocess.run(
                ["docker", "image", "inspect", self.image],
                capture_output=True,
                timeout=5,
                check=False,
            )
            return r.returncode == 0
        except Exception:
            return False

    def resolve_mode(self, override: str | None = None) -> str:
        mode = (override or self.settings.sandbox_mode or "auto").lower()
        if mode == "local":
            return "local"
        if mode == "docker":
            if not self.docker_available():
                raise RuntimeError(
                    f"Docker sandbox requested but image '{self.image}' is not built. "
                    "Run `viral-pakuri sandbox-build` first."
                )
            return "docker"
        # auto: use Docker when image exists, else seamlessly fall back to local
        return "docker" if self.docker_available() else "local"

    def build_image(self, project_root: Path | None = None) -> tuple[bool, str]:
        root = project_root or Path.cwd()
        dockerfile = root / "Dockerfile.sandbox"
        if not dockerfile.exists():
            # Locate relative to installed editable package
            pkg_root = Path(__file__).resolve().parents[2]
            if (pkg_root / "Dockerfile.sandbox").exists():
                root = pkg_root
                dockerfile = pkg_root / "Dockerfile.sandbox"
        if not dockerfile.exists():
            return False, f"Dockerfile.sandbox not found under {root}"

        proc = subprocess.run(
            ["docker", "build", "-f", str(dockerfile), "-t", self.image, str(root)],
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        output = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode == 0, output[-2000:]

    def run_stage1_in_docker(
        self,
        source: str,
        package_dir: Path,
        slug: str,
        title_override: str | None,
        platform: str,
    ) -> dict[str, Any]:
        package_dir = package_dir.resolve()
        package_dir.mkdir(parents=True, exist_ok=True)
        # Ensure container uid 10001 can write inside the single bound output directory
        uid_gid = f"{os.getuid()}:{os.getgid()}" if hasattr(os, "getuid") else "10001:10001"

        is_url = source.startswith("http://") or source.startswith("https://")
        mounts = ["-v", f"{package_dir}:/work/out:rw"]
        container_source = source
        if not is_url:
            src_path = Path(source).expanduser().resolve()
            if not src_path.exists():
                raise FileNotFoundError(f"Local video file not found: {src_path}")
            mounts.extend(["-v", f"{src_path}:/work/input{src_path.suffix}:ro"])
            container_source = f"/work/input{src_path.suffix}"

        payload = json.dumps(
            {
                "source": container_source,
                "slug": slug,
                "title_override": title_override,
                "platform": platform,
            },
            ensure_ascii=False,
        )

        cmd = [
            "docker",
            "run",
            "--rm",
            "--user",
            uid_gid,
            "-e",
            "HOME=/tmp",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=512m",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=2g",
            "--cpus=2",
            "--pids-limit=128",
            "-e",
            "PAKURI_SANDBOX_OUT=/work/out",
            *mounts,
            self.image,
            payload,
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Docker sandbox dissection failed (exit {proc.returncode}): "
                f"{(proc.stderr or proc.stdout).strip()[-800:]}"
            )

        handoff_file = package_dir / ".sandbox_stage1.json"
        if not handoff_file.exists():
            raise RuntimeError("Docker sandbox exited 0 but did not write .sandbox_stage1.json")
        data = json.loads(handoff_file.read_text(encoding="utf-8"))
        try:
            handoff_file.unlink()
        except Exception:
            pass
        return data
