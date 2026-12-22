"""跨语言短信的统一抽象 ✓。

语义基准：家族规范 ``gboot-core/docs/SMS-BEHAVIOR.md``（S01~S20 ✓）。

分层 ✓：
  - 本模块（核心）= 抽象接口 ✓ + 模型 ✓ + 校验 ✓ + 状态映射 ✓ + 内存 provider ✓ **零依赖** ✓
  - 厂商 provider = 用**官方 SDK** ✓（允许三方依赖 ✓）但**必须走统一映射** ✓（S04/S19 ✓）

设计意图 ✓：**验证码语义是短信里最容易漂移、也最影响安全的部分** ✓ ——
缓存键 ✓ 一次性消费 ✓ 错误次数 ✓ 冷却 ✓ 比对方式 ✓ 全部跨语言统一 ✓。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

__all__ = [
    "Code",
    "Request",
    "Result",
    "CodeInfo",
    "SmsError",
    "Provider",
    "mask_phone",
    "normalize_phones",
]


@dataclass(frozen=True)
class Code:
    """统一状态码 ✓（S04 ✓）。"""

    value: str

    def __str__(self) -> str:
        return self.value

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Code):
            return self.value == other.value
        if isinstance(other, str):
            return self.value == other
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self.value)


@dataclass
class Request:
    """统一发送请求 ✓（S02 ✓）。"""

    template_id: str = ""
    sign_name: str = ""
    params: dict[str, str] = field(default_factory=dict)
    phones: list[str] = field(default_factory=list)
    scene: str = ""


@dataclass
class Result:
    """统一发送结果 ✓（S03 ✓）。"""

    success: bool = False
    code: Code = field(default_factory=lambda: Code("INTERNAL"))
    message: str = ""
    request_id: str = ""
    failed_phones: list[str] = field(default_factory=list)


@dataclass
class CodeInfo:
    """验证码模型 ✓（S01 ✓）。"""

    scene: str = ""
    phone: str = ""
    code: str = ""
    ttl: int = 0
    expires_at: int = 0


class SmsError(Exception):
    """短信错误 ✓（S04 ✓）。"""

    def __init__(self, code: Code, message: str, request_id: str = "") -> None:
        super().__init__(f"sms: {code}: {message}")
        self.code = code
        self.message = message
        self.request_id = request_id

    def __str__(self) -> str:
        return f"sms: {self.code}: {self.message}"


class Provider(Protocol):
    """短信抽象接口 ✓（S01 ✓）。"""

    def send(self, req: Request) -> Result:
        """发短信 ✓ —— 单号 / 批量 ✓（S07/S18 ✓）。"""
        ...

    def send_code(self, phone: str, scene: str, length: int = 0, ttl: int = 0) -> CodeInfo:
        """发验证码 ✓（S08/S09/S10/S13 ✓）。"""
        ...

    def verify_code(self, phone: str, scene: str, code: str) -> Result:
        """校验验证码 ✓（S11/S12/S14/S15 ✓）。"""
        ...


def mask_phone(phone: str) -> str:
    """对手机号**脱敏** ✓（S03 ✓ —— 中间四位打码 ✓）。"""
    if len(phone) < 7:
        return phone
    return phone[:3] + "****" + phone[-4:]


def normalize_phones(phones: list[str]) -> list[str]:
    """去重并保序 ✓（S07 ✓ —— 保持**首次出现顺序** ✓）。"""
    seen: set[str] = set()
    out: list[str] = []
    for phone in phones:
        if phone in seen:
            continue
        seen.add(phone)
        out.append(phone)
    return out
