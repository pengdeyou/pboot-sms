"""校验与验证码生成 ✓（S05~S16 ✓）。"""

from __future__ import annotations

import hmac
import secrets

from .sms import Code, Request, SmsError
from .status import CODE_INVALID_PARAM, CODE_INVALID_PHONE, CODE_OK

__all__ = [
    "DEFAULT_CODE_LENGTH",
    "MIN_CODE_LENGTH",
    "MAX_CODE_LENGTH",
    "DEFAULT_CODE_TTL",
    "DEFAULT_MAX_ATTEMPTS",
    "DEFAULT_RESEND_COOLDOWN",
    "DEFAULT_MAX_PHONES",
    "DEFAULT_MAX_PARAMS",
    "CODE_CHARSET",
    "CODE_KEY_PREFIX",
    "validate_phone",
    "validate_request",
    "validate_code_request",
    "code_cache_key",
    "generate_code",
    "constant_time_equal",
]

#: 默认验证码长度 ✓（S08 ✓）。
DEFAULT_CODE_LENGTH = 6
#: 验证码**最短长度** ✓（S08 ✓）。
MIN_CODE_LENGTH = 4
#: 验证码**最长长度** ✓（S08 ✓）。
MAX_CODE_LENGTH = 8
#: 默认有效期（秒 ✓）✓（S10 ✓）。
DEFAULT_CODE_TTL = 300
#: 默认最大错误次数 ✓（S12 ✓）。
DEFAULT_MAX_ATTEMPTS = 5
#: 默认重发冷却（秒 ✓）✓（S13 ✓）。
DEFAULT_RESEND_COOLDOWN = 60
#: 单次发送号码上限 ✓（S07 ✓）。
DEFAULT_MAX_PHONES = 100
#: 模板参数个数上限 ✓（S06 ✓）。
DEFAULT_MAX_PARAMS = 10
#: 验证码字符集 ✓（S08 ✓ —— 数字 ✓ 去掉易混的 ``0`` ``1`` ✓）。
CODE_CHARSET = "23456789"
#: 验证码缓存键前缀 ✓（S09 ✓）。
CODE_KEY_PREFIX = "sms:code"


def validate_phone(phone: str) -> bool:
    """校验手机号 ✓（S05 ✓）。

    中国大陆 ✓：`1` 开头 + 第二位 `3~9` + 9 位数字 ✓；
    国际（E.164 ✓）：`+` 开头 + ≤ 15 位数字 ✓。
    """
    if not phone:
        return False
    if phone.startswith("+"):
        digits = phone[1:]
        if not digits or len(digits) > 15:
            return False
        return digits.isdigit() and digits.isascii()
    if len(phone) != 11:
        return False
    if phone[0] != "1" or not ("3" <= phone[1] <= "9"):
        return False
    return phone.isdigit() and phone.isascii()


def validate_request(req: Request) -> Code:
    """校验发送请求 ✓（S06/S07 ✓）。

    合法 → ``OK`` ✓；不合法 → 统一错误码 ✓。
    """
    if not req.template_id:
        return CODE_INVALID_PARAM
    if not req.sign_name:
        return CODE_INVALID_PARAM
    if len(req.params) > DEFAULT_MAX_PARAMS:
        return CODE_INVALID_PARAM
    for key, value in req.params.items():
        if not key or not value:
            return CODE_INVALID_PARAM
    if not req.phones:
        return CODE_INVALID_PARAM
    if len(req.phones) > DEFAULT_MAX_PHONES:
        return CODE_INVALID_PARAM
    # 列表内**有非法号码 → 整批拒绝** ✓（S07 ✓ 不部分发送 ✓）
    for phone in req.phones:
        if not validate_phone(phone):
            return CODE_INVALID_PHONE
    return CODE_OK


def validate_code_request(phone: str, scene: str, length: int, ttl: int) -> Code:
    """校验验证码发送请求 ✓（S08/S16 ✓）。"""
    if not validate_phone(phone):
        return CODE_INVALID_PHONE
    if not scene:
        return CODE_INVALID_PARAM
    if length < 0 or length > MAX_CODE_LENGTH:
        return CODE_INVALID_PARAM
    if 0 < length < MIN_CODE_LENGTH:
        return CODE_INVALID_PARAM
    if ttl < 0:
        return CODE_INVALID_PARAM
    return CODE_OK


def code_cache_key(scene: str, phone: str) -> str:
    """生成验证码**缓存键** ✓（S09 ✓）。

    形态 ✓：``sms:code:{scene}:{phone}`` ✓ —— 段间用 `:` ✓
    **原样拼接** ✓（不编码 ✓ 不转义 ✓）phone 用**原始号码** ✓。
    """
    return f"{CODE_KEY_PREFIX}:{scene}:{phone}"


def generate_code(length: int) -> str:
    """生成验证码 ✓（S08 ✓）。

    默认 **6 位** ✓ · 字符集 ``23456789`` ✓ · **密码学安全随机源** ✓。
    """
    if length < 0 or length > MAX_CODE_LENGTH:
        raise SmsError(CODE_INVALID_PARAM, "验证码长度越界")
    if length == 0:
        length = DEFAULT_CODE_LENGTH
    if length < MIN_CODE_LENGTH:
        raise SmsError(CODE_INVALID_PARAM, "验证码长度越界")
    return "".join(secrets.choice(CODE_CHARSET) for _ in range(length))


def constant_time_equal(left: str, right: str) -> bool:
    """**常量时间**比较 ✓（S14 ✓ —— 防时序攻击 ✓ 不能用短路比较 ✓）。"""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))
