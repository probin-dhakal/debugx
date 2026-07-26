"""Unit tests for debugx.utils.masking -- the security-critical module."""

from __future__ import annotations

from dataclasses import dataclass

from debugx.constants import MASK_TOKEN
from debugx.utils.masking import (
    contains_secret_pattern,
    is_sensitive_key,
    mask_environment,
    mask_object,
    mask_string,
    mask_value,
)


class TestIsSensitiveKey:
    def test_matches_common_secret_names(self) -> None:
        for key in ["password", "PASSWORD", "api_key", "API_KEY", "secret_token", "AWS_SECRET_ACCESS_KEY"]:
            assert is_sensitive_key(key), key

    def test_does_not_match_benign_names(self) -> None:
        for key in ["username", "hostname", "path", "count", "version"]:
            assert not is_sensitive_key(key), key

    def test_allowlist_overrides_substring_match(self) -> None:
        assert not is_sensitive_key("session_timeout")

    def test_non_string_keys_are_never_sensitive(self) -> None:
        assert not is_sensitive_key(42)
        assert not is_sensitive_key(None)


class TestContainsSecretPattern:
    def test_detects_aws_access_key(self) -> None:
        assert contains_secret_pattern("AKIAIOSFODNN7EXAMPLE")

    def test_detects_jwt(self) -> None:
        token = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dQw4w9WgXcQ_dGRE1"
        assert contains_secret_pattern(token)

    def test_detects_bearer_token(self) -> None:
        assert contains_secret_pattern("Authorization: Bearer abc123def456ghi789")

    def test_detects_connection_string(self) -> None:
        assert contains_secret_pattern("postgres://user:hunter2@db.example.com:5432/mydb")

    def test_plain_text_is_not_flagged(self) -> None:
        assert not contains_secret_pattern("hello world, this is a normal log line")


class TestMaskString:
    def test_masks_embedded_secret_leaving_rest_intact(self) -> None:
        text = "connecting to postgres://user:hunter2@db.example.com/mydb now"
        result = mask_string(text)
        assert MASK_TOKEN in result
        assert "hunter2" not in result
        assert "connecting to" in result


class TestMaskValue:
    def test_masks_by_key_name(self) -> None:
        assert mask_value("password", "hunter2") == MASK_TOKEN

    def test_masks_by_value_pattern_even_with_benign_key(self) -> None:
        result = mask_value("notes", "key is AKIAIOSFODNN7EXAMPLE please rotate")
        assert "AKIAIOSFODNN7EXAMPLE" not in result

    def test_passthrough_when_disabled(self) -> None:
        assert mask_value("password", "hunter2", mask_secrets=False) == "hunter2"

    def test_benign_value_untouched(self) -> None:
        assert mask_value("hostname", "my-machine") == "my-machine"


class TestMaskObject:
    def test_masks_nested_dict(self) -> None:
        data = {"user": "alice", "details": {"password": "hunter2", "api_key": "sk-abcdef"}}
        masked = mask_object(data)
        assert masked["user"] == "alice"
        assert masked["details"]["password"] == MASK_TOKEN
        assert masked["details"]["api_key"] == MASK_TOKEN

    def test_masks_whole_subtree_when_parent_key_is_sensitive(self) -> None:
        data = {"credentials": {"username": "alice", "password": "hunter2"}}
        masked = mask_object(data)
        assert masked["credentials"] == MASK_TOKEN

    def test_masks_list_of_dicts(self) -> None:
        data = [{"token": "abc"}, {"name": "ok"}]
        masked = mask_object(data)
        assert masked[0]["token"] == MASK_TOKEN
        assert masked[1]["name"] == "ok"

    def test_masks_dataclass(self) -> None:
        @dataclass
        class Creds:
            username: str
            password: str

        masked = mask_object(Creds(username="alice", password="hunter2"))
        assert masked["username"] == "alice"
        assert masked["password"] == MASK_TOKEN

    def test_masks_arbitrary_object_via_dict(self) -> None:
        class Config:
            def __init__(self) -> None:
                self.secret_key = "topsecret"
                self.debug = True

        masked = mask_object(Config())
        assert masked["secret_key"] == MASK_TOKEN
        assert masked["debug"] is True

    def test_does_not_mutate_input(self) -> None:
        data = {"password": "hunter2"}
        mask_object(data)
        assert data["password"] == "hunter2"

    def test_tuple_roundtrips_as_tuple(self) -> None:
        result = mask_object((1, 2, "password"))
        assert isinstance(result, tuple)

    def test_disabled_is_noop(self) -> None:
        data = {"password": "hunter2"}
        assert mask_object(data, mask_secrets=False) is data


class TestMaskEnvironment:
    def test_masks_environment_mapping(self) -> None:
        env = {"HOME": "/home/user", "API_KEY": "sk-12345"}
        masked = mask_environment(env)
        assert masked["HOME"] == "/home/user"
        assert masked["API_KEY"] == MASK_TOKEN
