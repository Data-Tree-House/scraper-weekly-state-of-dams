from dataclasses import dataclass
from datetime import date


@dataclass
class DamReport:
    dam: str
    river: str | None
    fsc: float | None
    level: float
    is_outdated: bool
    reported_on: date
