from dataclasses import dataclass


@dataclass
class HealthMonitor:
    last_market_step: int = -1
    messages: list[str] | None = None

    def __post_init__(self) -> None:
        self.messages = [] if self.messages is None else self.messages

    def observe(self, step: int) -> None:
        self.last_market_step = step

    def healthy(self, current_step: int, max_age: int = 3) -> bool:
        return self.last_market_step >= 0 and current_step - self.last_market_step <= max_age

    def record(self, message: str) -> None:
        self.messages.append(message)

