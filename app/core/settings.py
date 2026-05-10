"""
Application settings.

Tất cả URL/cấu hình runtime đều load từ biến môi trường, dễ thay khi
chuyển từ Colab này sang Colab khác (Pinggy URL đổi mỗi lần restart).

Cách dùng: tạo file .env ở thư mục gốc dự án (cùng cấp run.py),
ví dụ:
    OLLAMA_BASE_URL=https://abc123-xx.a.free.pinggy.link
    OLLAMA_MODEL=gpt-oss:20b
    INTENT_SERVER_URL=https://def456-yy.a.free.pinggy.link
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List

try:
    # Tự động load .env nếu có python-dotenv
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


@dataclass
class Settings:
    # ---------- Ollama (gpt-oss-20b on Colab) ----------
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        ).rstrip("/")
    )
    ollama_model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "gpt-oss:20b")
    )
    ollama_timeout: int = field(
        default_factory=lambda: int(os.getenv("OLLAMA_TIMEOUT", "180"))
    )

    # ---------- Intent server (Lab 2 model on Colab) ----------
    # Mode: "remote" (HTTP) hoặc "local" (load checkpoint trực tiếp - cần GPU)
    intent_mode: str = field(
        default_factory=lambda: os.getenv("INTENT_MODE", "remote")
    )
    intent_server_url: str = field(
        default_factory=lambda: os.getenv(
            "INTENT_SERVER_URL", "http://localhost:8000"
        ).rstrip("/")
    )
    intent_checkpoint_dir: str = field(
        default_factory=lambda: os.getenv(
            "INTENT_CHECKPOINT_DIR", "checkpoints/banking-intent-unsloth"
        )
    )
    intent_timeout: int = field(
        default_factory=lambda: int(os.getenv("INTENT_TIMEOUT", "60"))
    )

    # ---------- App ----------
    app_host: str = field(default_factory=lambda: os.getenv("APP_HOST", "0.0.0.0"))
    app_port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8080")))

    # 10 intent labels như đã train ở Lab 2
    intent_labels: List[str] = field(
        default_factory=lambda: [
            "activate_my_card",
            "age_limit",
            "apple_pay_or_google_pay",
            "atm_support",
            "automatic_top_up",
            "balance_not_updated_after_bank_transfer",
            "balance_not_updated_after_cheque_or_cash_deposit",
            "beneficiary_not_allowed",
            "cancel_transfer",
            "card_about_to_expire",
        ]
    )

    # Ngưỡng phân loại
    intent_confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("INTENT_CONF_THRESHOLD", "0.6"))
    )
    min_response_length: int = field(
        default_factory=lambda: int(os.getenv("MIN_RESPONSE_LENGTH", "30"))
    )


# Singleton dùng toàn app
settings = Settings()
