"""统一配置模型。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SpiderConfig:
    """全局爬虫配置，可在实例化客户端时传入或按需覆盖。"""

    cookie: str | None = None
    reference_path: Path | None = None
    output_dir: Path = field(default_factory=lambda: Path("output"))
    sleep_seconds: float = 0.0
    page_size: int = 20
    request_timeout: int = 15

    def __post_init__(self) -> None:
        self.output_dir = Path(self.output_dir)
        if self.reference_path is not None:
            self.reference_path = Path(self.reference_path)
