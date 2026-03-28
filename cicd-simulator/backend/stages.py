import random
import time
from abc import ABC, abstractmethod
from datetime import datetime

from models import StageResult, StageStatus


class StageExecutor(ABC):
    """Abstract base class for all pipeline stage executors."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def execute(self, context: dict) -> StageResult:
        pass

    def _build_result(
        self,
        status: StageStatus,
        duration: float,
        logs: list[str],
        started_at: datetime,
    ) -> StageResult:
        finished_at = datetime.now()
        return StageResult(
            stage_name=self.name,
            status=status,
            duration_seconds=duration,
            logs=logs,
            started_at=started_at,
            finished_at=finished_at,
        )


class CheckoutStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Checkout SCM"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(3, 7)
        branch = context.get("branch", "main")
        commit = context.get("commit_hash", "abc1234")
        logs = [
            f"Cloning repository from origin...",
            f"Switched to branch '{branch}'",
            f"HEAD is now at {commit}",
            "Workspace clean. Checkout complete.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class ToolInstallStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Tool Install"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(2, 5)
        logs = [
            "Verifying tool versions...",
            "Python 3.11.4 - OK",
            "pip 23.2.1 - OK",
            "Installing dependencies from requirements.txt...",
            "All dependencies installed successfully.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class PreConfigStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Pre-Config Pipeline"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(8, 15)
        logs = [
            "Loading environment variables...",
            "Validating configuration schema...",
            f"Environment: {context.get('environment', 'production')}",
            "Secrets injected from vault.",
            "Pre-configuration complete.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class BuildStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Build Jar"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        fail_probability = context.get("fail_probability", 0.1)
        duration = random.uniform(90, 200)
        should_fail = random.random() < fail_probability

        if should_fail:
            logs = [
                "Compiling source files...",
                "ERROR: Compilation failed.",
                "  -> src/main.py:42: SyntaxError: unexpected token",
                "Build process terminated with exit code 1.",
            ]
            return self._build_result(StageStatus.FAILED, duration, logs, started_at)

        logs = [
            "Compiling source files...",
            "Running unit compilation checks...",
            "Packaging artifact: app-1.0.0.jar",
            f"Build successful. Artifact size: {random.randint(12, 45)} MB",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class BuildImageStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Build Image"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        fail_probability = context.get("fail_probability", 0.1)
        duration = random.uniform(15, 40)
        should_fail = random.random() < fail_probability

        if should_fail:
            logs = [
                "Reading Dockerfile...",
                "Step 1/8: FROM python:3.11-slim",
                "ERROR: Base image not found or registry unreachable.",
                "Docker build failed with exit code 1.",
            ]
            return self._build_result(StageStatus.FAILED, duration, logs, started_at)

        image_tag = context.get("commit_hash", "latest")[:7]
        logs = [
            "Reading Dockerfile...",
            "Step 1/8: FROM python:3.11-slim -> OK",
            "Step 2/8: COPY requirements.txt -> OK",
            "Step 3/8: RUN pip install -> OK",
            f"Successfully built image: app:{image_tag}",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class PushArtifactsStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Push Artifacts"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(20, 45)
        image_tag = context.get("commit_hash", "latest")[:7]
        logs = [
            "Authenticating with artifact registry...",
            f"Pushing app:{image_tag} to registry...",
            "Layer 1/5 pushed",
            "Layer 5/5 pushed",
            f"Digest: sha256:{random.randbytes(8).hex()}",
            "Artifact push complete.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class TagImageStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Tag Docker Image"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(2, 6)
        image_tag = context.get("commit_hash", "latest")[:7]
        env = context.get("environment", "production")
        logs = [
            f"Tagging app:{image_tag} as app:{env}-latest",
            f"Tagging app:{image_tag} as app:stable",
            "Tags applied successfully.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class DeployStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Deploy"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        fail_probability = context.get("fail_probability", 0.1)
        duration = random.uniform(20, 40)
        should_fail = random.random() < fail_probability

        if should_fail:
            logs = [
                "Connecting to deployment target...",
                "Stopping previous containers...",
                "ERROR: Health check failed after deployment.",
                "Rolling back to previous stable version...",
                "Rollback complete. Deploy failed.",
            ]
            return self._build_result(StageStatus.FAILED, duration, logs, started_at)

        env = context.get("environment", "production")
        logs = [
            f"Deploying to {env} environment...",
            "Stopping previous containers...",
            "Starting new containers...",
            "Health check passed.",
            f"Application live at https://app.{env}.example.com",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


class PostActionsStageExecutor(StageExecutor):
    @property
    def name(self) -> str:
        return "Post Actions"

    def execute(self, context: dict) -> StageResult:
        started_at = datetime.now()
        duration = random.uniform(2, 8)
        logs = [
            "Sending build notification to Slack...",
            "Cleaning up temporary workspace files...",
            "Archiving build logs...",
            "Post-pipeline actions complete.",
        ]
        return self._build_result(StageStatus.SUCCESS, duration, logs, started_at)


STAGE_EXECUTOR_REGISTRY: dict[str, type[StageExecutor]] = {
    "Checkout SCM": CheckoutStageExecutor,
    "Tool Install": ToolInstallStageExecutor,
    "Pre-Config Pipeline": PreConfigStageExecutor,
    "Build Jar": BuildStageExecutor,
    "Build Image": BuildImageStageExecutor,
    "Push Artifacts": PushArtifactsStageExecutor,
    "Tag Docker Image": TagImageStageExecutor,
    "Deploy": DeployStageExecutor,
    "Post Actions": PostActionsStageExecutor,
}
