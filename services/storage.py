"""Simple JSON-file persistence for the ResearchLens AI workspace."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from services.demo_data import get_demo_state, get_empty_state

_LOCK = threading.Lock()


class WorkspaceStorage:
    """Thread-safe JSON storage for uploaded papers and analysis results."""

    def __init__(self, state_file: Path, upload_dir: Path):
        self.state_file = state_file
        self.upload_dir = upload_dir
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def load(self, seed_demo_if_missing: bool = True) -> dict:
        with _LOCK:
            if not self.state_file.exists():
                state = get_demo_state() if seed_demo_if_missing else get_empty_state()
                self._write_unlocked(state)
                return state
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict) or "papers" not in data:
                    raise ValueError("Invalid state structure")
                # Clean any legacy provider/model labels saved by earlier versions
                for p in data.get("papers", []):
                    eng = str(p.get("analysis_engine") or "")
                    if "gemini" in eng.lower():
                        p["analysis_engine"] = "Smart AI Engine"
                    if isinstance(p.get("warnings"), list):
                        p["warnings"] = [
                            w for w in p["warnings"]
                            if not any(t in str(w).lower() for t in ("gemini", "503", "unavailable"))
                        ]
                return data
            except (json.JSONDecodeError, OSError, ValueError):
                state = get_demo_state() if seed_demo_if_missing else get_empty_state()
                self._write_unlocked(state)
                return state

    def save(self, state: dict) -> dict:
        with _LOCK:
            state["last_updated"] = datetime.now(timezone.utc).isoformat()
            self._write_unlocked(state)
            return state

    def _write_unlocked(self, state: dict) -> None:
        tmp_path = self.state_file.with_suffix(".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        tmp_path.replace(self.state_file)

    def load_sample_data(self) -> dict:
        return self.save(get_demo_state())

    def clear_workspace(self) -> dict:
        """Delete all saved papers, uploaded PDF files, and generated gaps."""
        with _LOCK:
            for item in self.upload_dir.glob("*.pdf"):
                try:
                    item.unlink()
                except OSError:
                    pass
            state = get_empty_state()
            self._write_unlocked(state)
            return state

    def delete_paper(self, paper_id: str) -> tuple[bool, dict]:
        state = self.load(seed_demo_if_missing=False)
        original_len = len(state.get("papers", []))
        removed = None
        remaining = []
        for p in state.get("papers", []):
            if p.get("id") == paper_id:
                removed = p
            else:
                remaining.append(p)

        if len(remaining) == original_len:
            return False, state

        # Delete physical PDF file if stored locally
        stored_name = removed.get("stored_filename") if removed else None
        if stored_name:
            target = self.upload_dir / stored_name
            if target.exists() and target.is_file():
                try:
                    target.unlink()
                except OSError:
                    pass

        state["papers"] = remaining

        # Update supporting references in gaps
        valid_ids = {p["id"] for p in remaining}
        updated_gaps = []
        for gap in state.get("research_gaps", []):
            ids = [pid for pid in gap.get("supporting_paper_ids", []) if pid in valid_ids]
            if ids or len(remaining) == 0:
                if not ids:
                    continue
                titles_map = {p["id"]: p["title"] for p in remaining}
                gap["supporting_paper_ids"] = ids
                gap["supporting_paper_titles"] = [titles_map[pid] for pid in ids]
                updated_gaps.append(gap)
        state["research_gaps"] = updated_gaps
        if not remaining:
            state["is_sample_loaded"] = False
            state["synthesis_overview"] = ""

        return True, self.save(state)
