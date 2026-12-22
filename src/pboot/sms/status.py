"""统一状态码与厂商映射 ✓（S04/S19/S20 ✓）。"""

from __future__ import annotations

from .sms import Code

__all__ = [
    "CODE_OK",
    "CODE_INVALID_PARAM",
    "CODE_INVALID_PHONE",
    "CODE_INVALID_TEMPLATE",
    "CODE_THROTTLED",
    "CODE_QUOTA_EXCEEDED",
    "CODE_INVALID_CREDENTIALS",
    "CODE_UNAVAILABLE",
    "CODE_INTERNAL",
    "CODE_INVALID",
    "CODE_EXPIRED",
    "CODE_LOCKED",
    "CODE_NOT_FOUND",
    "CODE_COOLDOWN",
    "VENDOR_CODE_MAP",
    "map_vendor_code",
    "is_retryable",
]

CODE_OK = Code("OK")
CODE_INVALID_PARAM = Code("INVALID_PARAM")
CODE_INVALID_PHONE = Code("INVALID_PHONE")
CODE_INVALID_TEMPLATE = Code("INVALID_TEMPLATE")
CODE_THROTTLED = Code("THROTTLED")
CODE_QUOTA_EXCEEDED = Code("QUOTA_EXCEEDED")
CODE_INVALID_CREDENTIALS = Code("INVALID_CREDENTIALS")
CODE_UNAVAILABLE = Code("UNAVAILABLE")
CODE_INTERNAL = Code("INTERNAL")
CODE_INVALID = Code("CODE_INVALID")
CODE_EXPIRED = Code("CODE_EXPIRED")
CODE_LOCKED = Code("CODE_LOCKED")
CODE_NOT_FOUND = Code("CODE_NOT_FOUND")
CODE_COOLDOWN = Code("CODE_COOLDOWN")

#: 厂商码 → 统一码 ✓（S19 ✓）—— key 用**小写**匹配 ✓。
VENDOR_CODE_MAP: dict[str, Code] = {
    "ok": CODE_OK,
    "success": CODE_OK,
    "delivered": CODE_OK,
    "invalidparameter": CODE_INVALID_PARAM,
    "invalidparameters": CODE_INVALID_PARAM,
    "invalidparam": CODE_INVALID_PARAM,
    "invalidrequest": CODE_INVALID_PARAM,
    "malformedparameter": CODE_INVALID_PARAM,
    "templatenotfound": CODE_INVALID_TEMPLATE,
    "templatemiss": CODE_INVALID_TEMPLATE,
    "templateisnotexist": CODE_INVALID_TEMPLATE,
    "isv.sms_template_illegal": CODE_INVALID_TEMPLATE,
    "limitexceeded": CODE_THROTTLED,
    "isv.business_limit_control": CODE_THROTTLED,
    "islocked": CODE_THROTTLED,
    "too frequent": CODE_THROTTLED,
    "isv.out_of_service": CODE_QUOTA_EXCEEDED,
    "outofservice": CODE_QUOTA_EXCEEDED,
    "balanceisnotenough": CODE_QUOTA_EXCEEDED,
    "isv.sms_signature_illegal": CODE_INVALID_CREDENTIALS,
    "isv.sms_template_illegal_2": CODE_INVALID_CREDENTIALS,
    "signatureincorrect": CODE_INVALID_CREDENTIALS,
    "unauthorized": CODE_INVALID_CREDENTIALS,
    # 网络类 ✓（**不归 INTERNAL** ✓）
    "networkerror": CODE_UNAVAILABLE,
    "networktimeout": CODE_UNAVAILABLE,
    "timeout": CODE_UNAVAILABLE,
    "serviceunavailable": CODE_UNAVAILABLE,
    "internalerror": CODE_UNAVAILABLE,
    "500": CODE_UNAVAILABLE,
    "502": CODE_UNAVAILABLE,
    "503": CODE_UNAVAILABLE,
    "504": CODE_UNAVAILABLE,
}


def map_vendor_code(vendor_code: str) -> Code:
    """把厂商码**映射**成统一码 ✓（S19 ✓）—— 未知 → INTERNAL ✓。"""
    if not vendor_code:
        return CODE_INTERNAL
    return VENDOR_CODE_MAP.get(vendor_code.strip().lower(), CODE_INTERNAL)


def is_retryable(code: Code) -> bool:
    """判断该状态**能否重试** ✓（S20 ✓）。

    THROTTLED / UNAVAILABLE → **可重试** ✓；
    QUOTA_EXCEEDED → **不可重试** ✓（要等额度恢复 ✓）；
    INVALID_* / CODE_* → **不可重试** ✓；INTERNAL → **不可重试** ✓。
    """
    return code in (CODE_THROTTLED, CODE_UNAVAILABLE)
