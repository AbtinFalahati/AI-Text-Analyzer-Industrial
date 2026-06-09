from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AnalysisResult:
    tokens: list[tuple[str, int]]
    total_tokens: int
    source_lines: int = 0
    bytes_read: int = 0

    @property
    def total_unique_tokens(self) -> int:
        return len(self.tokens)


@dataclass(frozen=True)
class OperationResult:
    success: bool
    code: int
    message: str
    data: Optional[AnalysisResult] = None


@dataclass(frozen=True)
class BatchItemResult:
    input_path: str
    output_path: str
    success: bool
    code: int
    message: str
    data: Optional[AnalysisResult] = None


@dataclass(frozen=True)
class BatchResult:
    items: list[BatchItemResult]

    @property
    def success_count(self) -> int:
        return sum(1 for item in self.items if item.success)

    @property
    def failure_count(self) -> int:
        return len(self.items) - self.success_count

    @property
    def total_files(self) -> int:
        return len(self.items)
