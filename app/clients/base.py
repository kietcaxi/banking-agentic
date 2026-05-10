"""
Base interface cho mọi LLM client.

PDF: "this file can still be used as an abstraction layer so that all
model-calling components follow a consistent interface."
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseLLMClient(ABC):
    """Interface chung cho mọi client gọi model sinh văn bản."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 512,
        **kwargs: Any,
    ) -> str:
        """Sinh text từ prompt và trả về chuỗi raw."""
        raise NotImplementedError

    @abstractmethod
    def health(self) -> Dict[str, Any]:
        """Kiểm tra kết nối tới server."""
        raise NotImplementedError
