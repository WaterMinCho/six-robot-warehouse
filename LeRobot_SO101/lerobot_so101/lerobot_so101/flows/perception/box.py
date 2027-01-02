from dataclasses import dataclass


@dataclass(frozen=True)
class Box:
    label: str
    x: float
    y: float
    width: float
    height: float
    score: float
    metric: str = ''

    @property
    def center(self):
        return self.x + self.width / 2, self.y + self.height / 2
