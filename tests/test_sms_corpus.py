"""短信语料对照 ✓（S01~S20 ✓）。

与 Go / Java / PHP / Rust 跑**同一份语料** ✓ ——
同一输入 → 同一状态码 ✓ 同一验证码字符集 ✓ 同一缓存键 ✓。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pboot.sms import (
    CODE_CHARSET,
    CODE_COOLDOWN,
    CODE_EXPIRED,
    CODE_INTERNAL,
    CODE_INVALID,
    CODE_INVALID_PARAM,
    CODE_LOCKED,
    CODE_NOT_FOUND,
    CODE_OK,
    DEFAULT_CODE_LENGTH,
    DEFAULT_CODE_TTL,
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_MAX_PARAMS,
    DEFAULT_MAX_PHONES,
    DEFAULT_RESEND_COOLDOWN,
    MemoryProvider,
    Request,
    code_cache_key,
    generate_code,
    is_retryable,
    map_vendor_code,
    mask_phone,
    validate_code_request,
    validate_phone,
    validate_request,
)

CORPUS_PATH = Path(__file__).resolve().parent.parent / "testdata" / "sms_corpus.json"
PHONE = "13800138000"
SCENE = "login"


def corpus() -> dict:
    """读语料 ✓。"""
    return json.loads(CORPUS_PATH.read_text(encoding="utf-8"))


def test_corpus_phone() -> None:
    """逐条核对手机号校验 ✓（S05 ✓）。"""
    for item in corpus()["phone_cases"]:
        assert validate_phone(item["phone"]) == item["expect_valid"], item["id"]


def test_corpus_param() -> None:
    """逐条核对参数校验 ✓（S06/S17 ✓）。"""
    for item in corpus()["param_cases"]:
        code = validate_request(
            Request(
                template_id=item["template_id"],
                sign_name=item["sign_name"],
                params=item.get("params", {}),
                phones=[PHONE],
                scene=item.get("scene", ""),
            )
        )
        if item.get("expect_code"):
            assert str(code) == item["expect_code"], item["id"]


def test_corpus_code_request() -> None:
    """逐条核对验证码请求校验 ✓（S16 ✓）。"""
    for item in corpus().get("code_request_cases", []):
        code = validate_code_request(item.get("phone", PHONE), "", item.get("length", 0), 0)
        assert str(code) == item["expect_code"], item["id"]


def test_corpus_code_gen() -> None:
    """逐条核对验证码生成 ✓（S08 ✓）。"""
    for item in corpus()["code_gen_cases"]:
        if item.get("expect_code"):
            with pytest.raises(Exception) as excinfo:
                generate_code(item["length"])
            assert str(getattr(excinfo.value, "code", "")) == item["expect_code"], item["id"]
            continue
        value = generate_code(item["length"])
        if item.get("expect_length"):
            assert len(value) == item["expect_length"], item["id"]
        if item.get("expect_charset"):
            for char in value:
                assert char in item["expect_charset"], item["id"]


def test_corpus_code_key() -> None:
    """逐条核对缓存键 ✓（S09 ✓）。"""
    for item in corpus()["code_key_cases"]:
        assert code_cache_key(item["scene"], item["phone"]) == item["expect_key"], item["id"]


def test_corpus_verify() -> None:
    """逐条核对验证码语义 ✓（S11~S16 ✓）。"""
    for item in corpus()["verify_cases"]:
        provider = MemoryProvider()
        now = 1800000000.0
        provider.set_clock(lambda: now)

        action = item["action"]
        if action == "verify_correct":
            info = provider.send_code(PHONE, SCENE)
            result = provider.verify_code(PHONE, SCENE, info.code)
            assert str(result.code) == item["expect_code"], item["id"]
            # S11：成功 → **一次性消费** ✓
            again = provider.verify_code(PHONE, SCENE, info.code)
            assert again.code == CODE_NOT_FOUND, item["id"]
        elif action in ("verify_wrong", "verify_wrong_length"):
            provider.send_code(PHONE, SCENE)
            guess = "000000" if action == "verify_wrong" else "00"
            result = provider.verify_code(PHONE, SCENE, guess)
            assert str(result.code) == item["expect_code"], item["id"]
        elif action == "verify_wrong_repeat":
            provider.send_code(PHONE, SCENE)
            attempts = item.get("attempts", 1)
            result = None
            for _ in range(attempts):
                result = provider.verify_code(PHONE, SCENE, "000000")
            assert result is not None
            assert str(result.code) == item["expect_code"], item["id"]
        elif action == "verify_expired":
            provider.send_code(PHONE, SCENE, 0, 1)
            provider.set_clock(lambda: now + 2)
            result = provider.verify_code(PHONE, SCENE, "234567")
            assert str(result.code) == item["expect_code"], item["id"]
        elif action == "verify_absent":
            result = provider.verify_code(PHONE, SCENE, "234567")
            assert str(result.code) == item["expect_code"], item["id"]
        elif action == "verify_other_scene":
            provider.send_code(PHONE, SCENE)
            result = provider.verify_code(PHONE, "reset", "234567")
            assert str(result.code) == item["expect_code"], item["id"]
        elif action == "resend_immediately":
            provider.send_code(PHONE, SCENE)
            with pytest.raises(Exception) as excinfo:
                provider.send_code(PHONE, SCENE)
            assert str(getattr(excinfo.value, "code", "")) == item["expect_code"], item["id"]
        else:
            raise AssertionError(f"未知动作 {action}")


def test_corpus_batch() -> None:
    """逐条核对批量语义 ✓（S07/S18 ✓）。"""
    for item in corpus()["batch_cases"]:
        provider = MemoryProvider()
        sent: list[str] = []

        def hook(req: Request, _sent=sent) -> list[str]:
            _sent.extend(req.phones)
            return list(item.get("fail_phones", []))

        provider.send_func = hook
        result = provider.send(
            Request(
                template_id="SMS_1",
                sign_name="acme",
                params={"code": "123456"},
                phones=list(item["phones"]),
            )
        )
        if item.get("expect_code"):
            assert str(result.code) == item["expect_code"], item["id"]
        if item.get("expect_sent_count"):
            assert len(sent) == item["expect_sent_count"], item["id"]
        if item.get("expect_failed_count") is not None:
            assert len(result.failed_phones) == item["expect_failed_count"], item["id"]
        if item.get("expect_success"):
            assert result.success, item["id"]


def test_corpus_status() -> None:
    """逐条核对状态映射与可重试 ✓（S19/S20 ✓）。"""
    for item in corpus()["status_cases"]:
        if item.get("vendor"):
            assert str(map_vendor_code(item["vendor"])) == item["expect"], item["id"]
        if item.get("code"):
            assert is_retryable(item["code"]) == item["expect_retryable"], item["id"]


def test_corpus_code_set() -> None:
    """逐条核对统一状态码集合 ✓（S04 ✓）。"""
    from pboot.sms import status as status_module

    item = corpus()["code_set_case"]
    known = {
        str(value)
        for name, value in vars(status_module).items()
        if name.startswith("CODE_") and isinstance(value, type(CODE_OK))
    }
    for code in item["expect_codes"]:
        assert code in known, f"实现缺少统一状态码 {code}"


def test_corpus_defaults() -> None:
    """默认值与接口能力 ✓（S01/S02/S03/S10/S14 ✓）。"""
    item = corpus()["defaults_case"]
    provider = MemoryProvider()
    for name in item["expect_methods"]:
        assert hasattr(provider, name), f"内存实现缺少方法 {name}"
    assert DEFAULT_CODE_LENGTH == item["default_code_length"]
    assert DEFAULT_CODE_TTL == item["default_code_ttl_seconds"]
    assert DEFAULT_MAX_ATTEMPTS == item["default_max_attempts"]
    assert DEFAULT_RESEND_COOLDOWN == item["default_resend_cooldown_seconds"]
    assert CODE_CHARSET == item["default_code_charset"]
    assert DEFAULT_MAX_PHONES == item["default_max_phones"]
    assert DEFAULT_MAX_PARAMS == item["default_max_params"]
    assert mask_phone("13800138000") == item["expect_masked_phone"]


def test_corpus_covers_all_entries() -> None:
    """语料要覆盖规范里的每个编号 ✓。"""
    file = corpus()
    covered: set[str] = set()

    def mark(covers: str) -> None:
        for ident in covers.split(","):
            ident = ident.strip()
            if ident:
                covered.add(ident)

    for section in (
        "phone_cases",
        "param_cases",
        "code_gen_cases",
        "code_key_cases",
        "verify_cases",
        "batch_cases",
        "status_cases",
        "code_request_cases",
    ):
        for entry in file.get(section, []):
            mark(entry.get("covers", ""))
    mark(file["code_set_case"].get("covers", ""))
    mark(file["defaults_case"].get("covers", ""))

    for index in range(1, 21):
        ident = f"S{index:02d}"
        assert ident in covered, f"语料没覆盖 {ident}"
