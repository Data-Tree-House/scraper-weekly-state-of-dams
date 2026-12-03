from dataclasses import dataclass
from datetime import date


@dataclass
class DamReport:
    dam: str
    river: str | None
    fsc: float | None
    level: float
    is_stale: bool
    reported_at: date
