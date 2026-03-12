import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from app.config import Settings
from app.models import DocumentInput, SyncRunResponse, SyncStatusResponse
from app.services.ingestion import IngestionService


class SyncService:
    def __init__(self, settings: Settings, ingestion_service: IngestionService):
        self.settings = settings
        self.ingestion_service = ingestion_service
        self.project_root = Path(__file__).resolve().parents[2]
        self._last_run_at: datetime | None = None

    def run_sync_once(self) -> SyncRunResponse:
        run_at = datetime.now(UTC)
        sources = self._load_sources()
        state = self._load_state()

        documents_seen = 0
        documents_ingested = 0
        all_docs_to_ingest: list[DocumentInput] = []

        for source in sources:
            source_name = str(source.get("name", "unknown-source"))
            source_type = str(source.get("source_type", "wiki_doc"))
            docs = self._load_source_documents(source)

            for doc in docs:
                documents_seen += 1
                external_id = str(doc.get("external_id") or self._fallback_external_id(source_name, doc))
                signature = self._signature(doc)
                state_key = f"{source_name}::{external_id}"

                if state.get(state_key) == signature:
                    continue

                all_docs_to_ingest.append(
                    DocumentInput(
                        external_id=external_id,
                        title=str(doc.get("title") or "Untitled"),
                        content=str(doc.get("content") or ""),
                        source_type=source_type,
                        tags=[str(tag) for tag in doc.get("tags", [])],
                    )
                )
                state[state_key] = signature
                documents_ingested += 1

        if all_docs_to_ingest:
            _, chunks_ingested = self.ingestion_service.ingest_documents(all_docs_to_ingest)
        else:
            chunks_ingested = 0

        self._save_state(state)
        self._last_run_at = run_at

        return SyncRunResponse(
            sources_processed=len(sources),
            documents_seen=documents_seen,
            documents_ingested=documents_ingested,
            chunks_ingested=chunks_ingested,
            run_at=run_at,
        )

    def status(self) -> SyncStatusResponse:
        return SyncStatusResponse(
            enabled=self.settings.sync_enabled,
            interval_seconds=self.settings.sync_interval_seconds,
            state_file=self.settings.sync_state_file,
        )

    def last_run_at(self) -> datetime | None:
        return self._last_run_at

    def _load_sources(self) -> list[dict]:
        path = self._resolve_path(self.settings.sync_sources_file)
        if not path.exists():
            return []

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        sources = payload.get("sources", [])
        if not isinstance(sources, list):
            return []

        return [item for item in sources if isinstance(item, dict)]

    def _load_source_documents(self, source: dict) -> list[dict]:
        file_path = self._resolve_path(str(source.get("file") or ""))
        if not file_path.exists():
            return []

        with file_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        docs = payload.get("documents", [])
        if not isinstance(docs, list):
            return []

        return [item for item in docs if isinstance(item, dict)]

    def _load_state(self) -> dict[str, str]:
        path = self._resolve_path(self.settings.sync_state_file)
        if not path.exists():
            return {}

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        if not isinstance(payload, dict):
            return {}

        return {str(k): str(v) for k, v in payload.items()}

    def _save_state(self, state: dict[str, str]) -> None:
        path = self._resolve_path(self.settings.sync_state_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=True, indent=2)

    def _resolve_path(self, raw_path: str) -> Path:
        path = Path(raw_path)
        if path.is_absolute():
            return path
        return self.project_root / path

    def _signature(self, doc: dict) -> str:
        title = str(doc.get("title") or "")
        content = str(doc.get("content") or "")
        tags = ",".join(str(tag) for tag in doc.get("tags", []))
        payload = f"{title}\n{content}\n{tags}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _fallback_external_id(self, source_name: str, doc: dict) -> str:
        title = str(doc.get("title") or "untitled")
        basis = hashlib.sha256(f"{source_name}:{title}".encode("utf-8")).hexdigest()[:12]
        return f"{source_name}-{basis}"
