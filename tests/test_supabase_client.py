import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from dados.supabase.client import (
    AuthorizationSupabaseError,
    SupabaseClient,
    SupabaseConfig,
    TransientSupabaseError,
    build_operation_parameters,
    canonical_payload,
    quantize_stock_value,
)


class FakeResponse:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._body = body or {}
        self.content = json.dumps(self._body).encode()

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class SupabaseClientTests(unittest.TestCase):
    def test_auth_session_is_kept_in_memory_and_rpc_uses_bearer_token(self):
        session = FakeSession([
            FakeResponse(body={"access_token": "access-test", "refresh_token": "refresh-test",
                               "expires_in": 3600, "user": {"id": "u1"}}),
            FakeResponse(body={"ok": True}),
        ])
        client = SupabaseClient(SupabaseConfig("https://project.example", "anon-test"),
                                session=session, clock=lambda: 1_000)
        user = client.sign_in("user@example.com", "sample-password")
        response = client.rpc("health_check", {})
        self.assertEqual(user["id"], "u1")
        self.assertEqual(response, {"ok": True})
        self.assertEqual(session.calls[1][1]["headers"]["Authorization"], "Bearer access-test")
        self.assertEqual(client._access_token, "access-test")

    def test_expired_token_uses_refresh_token_rotation(self):
        session = FakeSession([
            FakeResponse(body={"access_token": "new", "refresh_token": "refresh-2", "expires_in": 3600}),
            FakeResponse(body={"state": "applied"}),
        ])
        client = SupabaseClient(SupabaseConfig("https://project.example", "anon"),
                                session=session, clock=lambda: 2_000)
        client._save_session({"access_token": "old", "refresh_token": "refresh-1", "expires_in": 1})
        self.assertEqual(client.rpc("apply", {})["state"], "applied")
        self.assertEqual(session.calls[0][0][1], "https://project.example/auth/v1/token")
        self.assertEqual(session.calls[0][1]["json"]["refresh_token"], "refresh-1")
        self.assertEqual(session.calls[1][1]["headers"]["Authorization"], "Bearer new")

    def test_config_refuses_plaintext_remote_urls_and_administrative_keys(self):
        with self.assertRaises(ValueError):
            SupabaseConfig.from_environment({"SUPABASE_URL": "http://remote.example",
                                             "SUPABASE_ANON_KEY": "public"})
        with self.assertRaises(ValueError):
            SupabaseConfig.from_environment({"SUPABASE_URL": "https://remote.example",
                                             "SUPABASE_ANON_KEY": "service_role-secret"})

    def test_config_reads_local_env_file_and_process_values_take_precedence(self):
        with tempfile.TemporaryDirectory() as pasta:
            env_path = Path(pasta) / ".env"
            env_path.write_text(
                'SUPABASE_URL="http://127.0.0.1:54321"\n'
                "SUPABASE_ANON_KEY=local-public-key\n"
                "SUPABASE_TIMEOUT=20\n",
                encoding="utf-8",
            )
            config = SupabaseConfig.from_environment(
                {"SUPABASE_TIMEOUT": "8"}, env_path=env_path
            )
        self.assertEqual(config.url, "http://127.0.0.1:54321")
        self.assertEqual(config.anon_key, "local-public-key")
        self.assertEqual(config.timeout, 8)

    def test_rpc_classifies_authorization_and_network_errors(self):
        client = SupabaseClient(SupabaseConfig("https://project.example", "anon"),
                                session=FakeSession([FakeResponse(403)]))
        client._save_session({"access_token": "x", "refresh_token": "y", "expires_in": 3600})
        with self.assertRaises(AuthorizationSupabaseError):
            client.rpc("f", {})

        class NetworkError(Exception):
            pass

        session = FakeSession([NetworkError("network down")])
        client = SupabaseClient(SupabaseConfig("https://project.example", "anon"), session=session)
        import requests
        session.responses[0] = requests.ConnectionError("offline")
        with self.assertRaises(TransientSupabaseError):
            client._request("GET", "/rest/v1/x")

        auth_client = SupabaseClient(SupabaseConfig("https://project.example", "anon"),
                                     session=FakeSession([FakeResponse(400)]))
        with self.assertRaises(AuthorizationSupabaseError):
            auth_client.sign_in("bad@example.com", "bad-password")

    def test_canonical_payload_hash_and_legacy_sql_rejection(self):
        payload = {"quantity": "1.250000", "type": "stock.exit.create"}
        params = build_operation_parameters(
            operation_id="op", establishment_id="tenant", device_id="device",
            operation_type="stock.exit.create", entity_id="exit", payload=payload,
            client_created_at="2026-11-13T12:00:00Z",
        )
        self.assertEqual(params["p_canonical_payload"], canonical_payload(payload))
        self.assertEqual(params["p_payload_sha256"], hashlib.sha256(
            params["p_canonical_payload"].encode("utf-8")).hexdigest())
        with self.assertRaises(ValueError):
            build_operation_parameters(operation_id="op", establishment_id="tenant",
                device_id="device", operation_type="legacy", entity_id="x",
                payload={"sql": "DELETE FROM produtos"}, client_created_at="now")

    def test_stock_values_use_explicit_six_decimal_half_up_rounding(self):
        self.assertEqual(str(quantize_stock_value("1.2345675")), "1.234568")
        self.assertEqual(str(quantize_stock_value("-1.2345675")), "-1.234568")

    def test_migrations_enable_rls_and_never_grant_direct_domain_writes(self):
        root = Path(__file__).resolve().parents[1]
        migrations = sorted((root / "supabase" / "migrations").glob("*.sql"))
        self.assertEqual(len(migrations), 2)
        sql = "\n".join(path.read_text(encoding="utf-8") for path in migrations).lower()
        self.assertIn("enable row level security", sql)
        self.assertIn("grant execute on function public.apply_sync_operation", sql)
        self.assertIn("revoke all on public.products", sql)
        self.assertIn("provision_first_global_admin", sql)
        self.assertIn("service_role", sql)
        self.assertIn("pg_advisory_xact_lock", sql)
        auth_config = (root / "supabase" / "config.toml").read_text(encoding="utf-8")
        self.assertIn("enable_signup = false", auth_config)
        py_source = "\n".join(p.read_text(encoding="utf-8") for p in (root / "dados").rglob("*.py"))
        self.assertNotIn("service_role_secret", py_source.lower())
        self.assertNotIn("SUPABASE_SERVICE_ROLE_KEY", py_source)


if __name__ == "__main__":
    unittest.main()
