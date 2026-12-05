from dataclasses import dataclass


@dataclass
class InventoryManager:
    max_inventory: int = 100
    inventory: int = 0

    def capacity(self, side: str) -> int:
        return max(0, self.max_inventory - self.inventory) if side == "buy" else max(0, self.max_inventory + self.inventory)

    def can_submit(self, side: str, quantity: int) -> bool:
        return 0 <= quantity <= self.capacity(side)

    def apply(self, side: str, quantity: int) -> None:
        self.inventory += quantity if side == "buy" else -quantity
        if abs(self.inventory) > self.max_inventory:
            raise ValueError("inventory limit breached")

