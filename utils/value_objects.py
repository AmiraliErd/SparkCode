import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PhoneNumber:
    value: str

    def __post_init__(self):
        if not re.fullmatch(r"09\d{9}", self.value):
            raise ValueError("شماره تلفن باید ۱۱ رقم باشد و با 09 شروع شود.")
