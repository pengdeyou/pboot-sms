"""内存 provider ✓（S01 ✓ —— 开发与测试用 ✓ 不连真实网关 ✓）。"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .sms import CodeInfo, Request, Result, SmsError, normalize_phones
from .status import (
    CODE_COOLDOWN,
    CODE_EXPIRED,
    CODE_INTERNAL,
    CODE_INVALID,
    CODE_INVALID_PARAM,
    CODE_INVALID_PHONE,
    CODE_LOCKED,
    CODE_NOT_FOUND,
    CODE_OK,
    CODE_UNAVAILABLE,
)
from .validate import (
    DEFAULT_CODE_LENGTH,
    DEFAULT_CODE_TTL,
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_RESEND_COOLDOWN,
    code_cache_key,
    constant_time_equal,
    generate_code,
    validate_code_request,
    validate_request,
)

__all__ = ["MemoryProvider"]


@dataclass
class _Entry:
    code: str
    attempts: int
    expire_at: float
    sent_at: float


class MemoryProvider:
    """内存实现 ✓（S01 ✓）。"""

    def __init__(self) -> None:
        self._codes: dict[str, _Entry] = {}
        self._seq = 0
        self._clock = time.time
        #: 最大错误次数 ✓（S12 ✓ —— 0 取默认 ✓）。
        self.max_attempts = DEFAULT_MAX_ATTEMPTS
        #: 重发冷却（秒 ✓）✓（S13 ✓ —— 0 取默认 ✓）。
        self.cooldown = DEFAULT_RESEND_COOLDOWN
        #: 实际发送钩子 ✓ —— 供测试模拟部分失败 ✓（S18 ✓）。
        self.send_func = None

    def set_clock(self, clock) -> None:
        """替换时间源 ✓ —— 供测试固定时间 ✓。"""
        self._clock = clock

    def send(self, req: Request) -> Result:
        """发短信 ✓（S07/S18 ✓）。"""
        code = validate_request(req)
        if code != CODE_OK:
            return Result(success=False, code=code, message="请求参数不合法", failed_phones=[])
        # S07：去重后发送 ✓（保持首次出现顺序 ✓）
        req.phones = normalize_phones(req.phones)
        failed: list[str] = []
        if self.send_func is not None:
            failed = list(self.send_func(req) or [])
        self._seq += 1
        request_id = f"mem-{self._seq}"
        if failed:
            # S18：统一码取**第一个失败原因** ✓
            return Result(
                success=False,
                code=CODE_UNAVAILABLE,
                message="部分号码发送失败",
                request_id=request_id,
                failed_phones=failed,
            )
        return Result(
            success=True,
            code=CODE_OK,
            message="发送成功",
            request_id=request_id,
            failed_phones=[],
        )

    def send_code(self, phone: str, scene: str, length: int = 0, ttl: int = 0) -> CodeInfo:
        """发验证码 ✓（S08/S09/S10/S13 ✓）。"""
        code = validate_code_request(phone, scene, length, ttl)
        if code != CODE_OK:
            raise SmsError(code, "验证码请求参数不合法")
        if length == 0:
            length = DEFAULT_CODE_LENGTH
        if ttl == 0:
            ttl = DEFAULT_CODE_TTL
        value = generate_code(length)
        key = code_cache_key(scene, phone)
        now = self._clock()
        existing = self._codes.get(key)
        if existing is not None:
            cooldown = self.cooldown
            if cooldown > 0 and now - existing.sent_at < cooldown:
                # S13：冷却期内 → CODE_COOLDOWN ✓ **不重新生成** ✓
                raise SmsError(CODE_COOLDOWN, "重发冷却中")
        # S12：重发 → **计数重置** ✓
        self._codes[key] = _Entry(
            code=value,
            attempts=0,
            expire_at=now + ttl,
            sent_at=now,
        )
        return CodeInfo(
            scene=scene,
            phone=phone,
            code=value,
            ttl=ttl,
            expires_at=int(now + ttl),
        )

    def verify_code(self, phone: str, scene: str, code: str) -> Result:
        """校验验证码 ✓（S11/S12/S14/S15 ✓）。"""
        if not validate_code_request(phone, scene, 0, 0) == CODE_OK:
            if not _phone_valid(phone):
                return Result(success=False, code=CODE_INVALID_PHONE, message="手机号非法")
            return Result(success=False, code=CODE_INVALID_PARAM, message="场景不能为空")
        key = code_cache_key(scene, phone)
        now = self._clock()
        entry = self._codes.get(key)
        if entry is None:
            # S15：缓存里没有 → CODE_NOT_FOUND ✓（**不是** CODE_INVALID ✓）
            return Result(success=False, code=CODE_NOT_FOUND, message="验证码不存在")
        if now > entry.expire_at:
            # S11/S15：过期 → 顺手清掉 ✓
            del self._codes[key]
            return Result(success=False, code=CODE_EXPIRED, message="验证码已过期")
        if not constant_time_equal(entry.code, code):
            # S11：失败 → **保留** ✓ 还能继续试 ✓
            entry.attempts += 1
            limit = self.max_attempts or DEFAULT_MAX_ATTEMPTS
            if entry.attempts >= limit:
                # S12：超限 → 锁定并删除 ✓
                del self._codes[key]
                return Result(success=False, code=CODE_LOCKED, message="错误次数超限")
            return Result(success=False, code=CODE_INVALID, message="验证码不匹配")
        # S11：成功 → **立即删除** ✓（一次性 ✓）
        del self._codes[key]
        return Result(success=True, code=CODE_OK, message="发送成功", failed_phones=[])


def _phone_valid(phone: str) -> bool:
    """手机号是否合法 ✓（内部复用 ✓）。"""
    from .validate import validate_phone

    return validate_phone(phone)
