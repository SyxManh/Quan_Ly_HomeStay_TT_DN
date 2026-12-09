from dataclasses import dataclass

@dataclass
class Session:
    token: str
    user: dict

    @property
    def role(self):
        return self.user.get("role","")
