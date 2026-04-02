import json
import hashlib
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
from typing import Optional
from pathlib import Path


@dataclass
class AuditEntry:
    """
    Entree du journal d'audit (Article 12 EU AI Act).

    Chaque interaction avec le systeme IA doit etre loguee
    de maniere immuable et tracable.
    """

    timestamp: str
    event_id: str
    event_type: str  # "inference", "detection", "redaction", "decision"
    user_id: Optional[str]
    system_component: str  # "prompt_injection", "hallucination", "pii", "compliance"
    input_hash: str
    output_summary: str
    risk_level: str
    action_taken: str
    confidence_score: float
    processing_time_ms: float
    metadata: dict
    integrity_hash: str


class AuditLogger:
    """
    Systeme de journalisation conforme EU AI Act.

    L'audit trail doit etre :
    - Immuable : On ne peut pas modifier les entrees passees
    - Tracable : Chaque action est reliee a un timestamp et utilisateur
    - Integre : Chaque entree a un hash pour detecter les alterations
    - Complete : Toutes les decisions du systeme sont loguees
    """

    def __init__(self, storage_path: str = "./audit_logs"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self._previous_hash = "GENESIS"

    def _compute_hash(self, data: dict) -> str:
        """Calcule un hash SHA-256 pour l'integrite."""
        content = json.dumps(data, sort_keys=True, default=str)
        combined = f"{self._previous_hash}:{content}"
        return hashlib.sha256(combined.encode()).hexdigest()

    def log(
        self,
        event_type: str,
        component: str,
        input_data: str,
        output_summary: str,
        risk_level: str = "low",
        action_taken: str = "none",
        confidence_score: float = 0.0,
        processing_time_ms: float = 0.0,
        user_id: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> AuditEntry:
        """Cree et stocke une entree d'audit."""
        # Hash de l'input (pas l'input brut pour la privacy)
        input_hash = hashlib.sha256(input_data.encode()).hexdigest()

        entry_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "user_id": user_id,
            "system_component": component,
            "input_hash": input_hash,
            "output_summary": output_summary[:500],
            "risk_level": risk_level,
            "action_taken": action_taken,
            "confidence_score": confidence_score,
            "processing_time_ms": processing_time_ms,
            "metadata": metadata or {},
        }

        integrity_hash = self._compute_hash(entry_data)
        entry_data["integrity_hash"] = integrity_hash
        self._previous_hash = integrity_hash

        entry = AuditEntry(**entry_data)

        # Stocker dans un fichier JSONL (une ligne par entree)
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        log_file = self.storage_path / f"audit_{today}.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(asdict(entry), default=str) + "\n")

        return entry

    def get_entries(
        self,
        date: Optional[str] = None,
        component: Optional[str] = None,
        risk_level: Optional[str] = None,
        limit: int = 100,
    ) -> list[dict]:
        """Recupere les entrees d'audit avec filtres optionnels."""
        if date is None:
            date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        log_file = self.storage_path / f"audit_{date}.jsonl"
        if not log_file.exists():
            return []

        entries = []
        with open(log_file, "r") as f:
            for line in f:
                if not line.strip():
                    continue
                entry = json.loads(line)
                if component and entry.get("system_component") != component:
                    continue
                if risk_level and entry.get("risk_level") != risk_level:
                    continue
                entries.append(entry)

        return entries[-limit:]

    def verify_integrity(self, date: Optional[str] = None) -> dict:
        """Verifie l'integrite de la chaine d'audit."""
        entries = self.get_entries(date=date, limit=10000)
        if not entries:
            return {"is_valid": True, "entries_checked": 0, "errors": []}

        errors = []
        prev_hash = "GENESIS"
        for i, entry in enumerate(entries):
            integrity_hash = entry.pop("integrity_hash", "")
            computed = hashlib.sha256(
                f"{prev_hash}:{json.dumps(entry, sort_keys=True, default=str)}".encode()
            ).hexdigest()
            if computed != integrity_hash:
                errors.append(f"Entry {i} ({entry.get('event_id')}): hash mismatch")
            prev_hash = integrity_hash
            entry["integrity_hash"] = integrity_hash

        return {
            "is_valid": len(errors) == 0,
            "entries_checked": len(entries),
            "errors": errors,
        }
