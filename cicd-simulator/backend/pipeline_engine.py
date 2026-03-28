import random
import string
from datetime import datetime
from typing import Optional

from models import (
    PipelineConfig,
    PipelineRun,
    PipelineStatus,
    StageResult,
    StageStatus,
)
from stages import STAGE_EXECUTOR_REGISTRY


class PipelineEngine:
    """Executes a pipeline configuration and returns the run result."""

    def run(
        self,
        config: PipelineConfig,
        run_number: int,
        fail_probability: float = 0.1,
    ) -> PipelineRun:
        commit_hash = self._generate_commit_hash()
        context = {
            "branch": config.branch,
            "commit_hash": commit_hash,
            "environment": "production",
            "fail_probability": fail_probability,
        }

        pipeline_run = PipelineRun(
            pipeline_id=config.name,
            run_number=run_number,
            trigger="Manual",
            branch=config.branch,
            commit_hash=commit_hash,
            status=PipelineStatus.RUNNING,
            stage_results=[],
            started_at=datetime.now(),
        )

        overall_status = PipelineStatus.SUCCESS
        total_duration = 0.0

        for stage_name in config.stages:
            executor_class = STAGE_EXECUTOR_REGISTRY.get(stage_name)
            if executor_class is None:
                continue

            executor = executor_class()
            result: StageResult = executor.execute(context)
            total_duration += result.duration_seconds
            pipeline_run.stage_results.append(result)

            if result.status == StageStatus.FAILED:
                overall_status = PipelineStatus.FAILED
                if config.fail_fast:
                    remaining = config.stages[
                        config.stages.index(stage_name) + 1 :
                    ]
                    for skipped_name in remaining:
                        pipeline_run.stage_results.append(
                            StageResult(
                                stage_name=skipped_name,
                                status=StageStatus.SKIPPED,
                                duration_seconds=0,
                                logs=["Stage skipped due to previous failure."],
                            )
                        )
                    break

        pipeline_run.status = overall_status
        pipeline_run.finished_at = datetime.now()
        pipeline_run.total_duration_seconds = total_duration
        return pipeline_run

    def _generate_commit_hash(self) -> str:
        chars = string.hexdigits[:16]
        return "".join(random.choices(chars, k=40))


class PipelineHistoryManager:
    """Manages the in-memory history of pipeline runs."""

    def __init__(self) -> None:
        self._runs: list[PipelineRun] = []

    def add_run(self, run: PipelineRun) -> None:
        self._runs.append(run)

    def get_all_runs(self) -> list[PipelineRun]:
        return list(reversed(self._runs))

    def get_run_count(self) -> int:
        return len(self._runs)

    def get_success_rate(self) -> float:
        if not self._runs:
            return 0.0
        successes = sum(
            1 for r in self._runs if r.status == PipelineStatus.SUCCESS
        )
        return round((successes / len(self._runs)) * 100, 1)

    def get_average_duration(self) -> float:
        if not self._runs:
            return 0.0
        total = sum(r.total_duration_seconds for r in self._runs)
        return round(total / len(self._runs), 1)

    def clear(self) -> None:
        self._runs.clear()
