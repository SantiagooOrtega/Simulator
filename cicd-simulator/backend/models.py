from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from typing import Optional
import uuid


class StageStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class PipelineStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


@dataclass
class StageResult:
    stage_name: str
    status: StageStatus
    duration_seconds: float
    logs: list[str]
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "stage_name": self.stage_name,
            "status": self.status.value,
            "duration_seconds": round(self.duration_seconds, 2),
            "logs": self.logs,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }


@dataclass
class PipelineRun:
    pipeline_id: str
    run_number: int
    trigger: str
    branch: str
    commit_hash: str
    status: PipelineStatus
    stage_results: list[StageResult]
    started_at: datetime
    finished_at: Optional[datetime] = None
    total_duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "pipeline_id": self.pipeline_id,
            "run_number": self.run_number,
            "trigger": self.trigger,
            "branch": self.branch,
            "commit_hash": self.commit_hash,
            "status": self.status.value,
            "stage_results": [s.to_dict() for s in self.stage_results],
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "total_duration_seconds": round(self.total_duration_seconds, 2),
        }


@dataclass
class PipelineConfig:
    name: str
    description: str
    stages: list[str]
    branch: str = "main"
    fail_fast: bool = True

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "stages": self.stages,
            "branch": self.branch,
            "fail_fast": self.fail_fast,
        }
