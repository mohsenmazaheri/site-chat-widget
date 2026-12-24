import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = "sitechat.db"
    shop_name: str = "our shop"
    model: str = "claude-opus-5-6"
    mode: str = "auto"  # auto | llm | demo
    allowed_origins: tuple[str, ...] = ()
    rate_limit_per_minute: int = 15

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ
        mode = env.get("SITECHAT_MODE", cls.mode)
        if mode not in ("auto", "llm", "demo"):
            raise ValueError(f"SITECHAT_MODE must be auto, llm or demo, not {mode!r}")
        origins = env.get("SITECHAT_ALLOWED_ORIGINS", "")
        return cls(
            db_path=env.get("SITECHAT_DB", cls.db_path),
            shop_name=env.get("SITECHAT_SHOP_NAME", cls.shop_name),
            model=env.get("SITECHAT_MODEL", cls.model),
            mode=mode,
            allowed_origins=tuple(o.strip().rstrip("/") for o in origins.split(",") if o.strip()),
            rate_limit_per_minute=int(env.get("SITECHAT_RATE_LIMIT", cls.rate_limit_per_minute)),
        )

    @property
    def use_llm(self) -> bool:
        if self.mode == "auto":
            return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
        return self.mode == "llm"
