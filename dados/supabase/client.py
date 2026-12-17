"""Cliente Supabase Auth/RPC sem credenciais administrativas no desktop.

Tokens vivem somente na memória deste objeto. A fila SQLite atual contém SQL
local legado e não deve ser enviada por este cliente.
"""

from dataclasses import dataclass
import hashlib
import json
import os
import time
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.parse import urlparse
from uuid import UUID

import requests


class SupabaseError(Exception):
    """Erro remoto base, sanitizado para não incluir credenciais nos logs."""


class TransientSupabaseError(SupabaseError):
    """Falha temporária de rede ou indisponibilidade do serviço."""


class AuthorizationSupabaseError(SupabaseError):
    """Sessão inválida, expirada ou sem autorização."""


class ConflictSupabaseError(SupabaseError):
    """Conflito de negócio confirmado pelo servidor."""


class RejectedSupabaseError(SupabaseError):
    """Operação rejeitada por validação ou regra não suportada."""


@dataclass(frozen=True)
class SupabaseConfig:
    url: str
    anon_key: str
    timeout: float = 15.0

    @classmethod
    def from_environment(cls, environ=None, env_path=None):
        if environ is None:
            environ = os.environ
        values = {}
        if env_path is not None or environ is os.environ:
            caminho = Path(env_path) if env_path is not None else Path(__file__).resolve().parents[2] / ".env"
            if caminho.is_file():
                for numero, linha in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
                    texto = linha.strip()
                    if not texto or texto.startswith("#"):
                        continue
                    chave, separador, valor = texto.partition("=")
                    chave = chave.strip()
                    if not separador or chave not in {"SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_TIMEOUT"}:
                        raise ValueError(f"Configuração inválida no arquivo .env, linha {numero}.")
                    valor = valor.strip()
                    if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in {"'", '"'}:
                        valor = valor[1:-1]
                    values[chave] = valor
        values.update(environ)
        environ = values
        url = environ.get("SUPABASE_URL", "").strip().rstrip("/")
        anon_key = environ.get("SUPABASE_ANON_KEY", "").strip()
        try:
            timeout = float(environ.get("SUPABASE_TIMEOUT", "15"))
        except ValueError:
            raise ValueError("SUPABASE_TIMEOUT deve ser um número positivo.") from None
        parsed = urlparse(url)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise ValueError("Configure uma URL válida em SUPABASE_URL.")
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"}:
            raise ValueError("A conexão remota exige HTTPS.")
        if not anon_key or any(name in anon_key.lower() for name in ("service_role", "secret")):
            raise ValueError("Configure somente a chave pública anon em SUPABASE_ANON_KEY.")
        if timeout <= 0:
            raise ValueError("SUPABASE_TIMEOUT deve ser positivo.")
        return cls(url=url, anon_key=anon_key, timeout=timeout)


class SupabaseClient:
    """Chamadas REST autenticadas ao Supabase Auth e a RPCs permitidas."""

    def __init__(self, config, session=None, clock=None):
        self.config = config
        self.session = session or requests.Session()
        self._clock = clock or time.time
        self._access_token = None
        self._refresh_token = None
        self._expires_at = 0

    @property
    def authenticated(self):
        return bool(self._access_token and self._expires_at > self._clock())

    def sign_in(self, email, password):
        if not str(email or "").strip() or not password:
            raise ValueError("Informe usuário e senha.")
        data = self._request(
            "POST",
            "/auth/v1/token",
            params={"grant_type": "password"},
            json={"email": email.strip(), "password": password},
            authenticated=False,
        )
        self._save_session(data)
        return data.get("user")

    def refresh_session(self):
        if not self._refresh_token:
            raise AuthorizationSupabaseError("A sessão expirou. Entre novamente.")
        data = self._request(
            "POST",
            "/auth/v1/token",
            params={"grant_type": "refresh_token"},
            json={"refresh_token": self._refresh_token},
            authenticated=False,
        )
        self._save_session(data)
        return data.get("user")

    def sign_out(self):
        try:
            if self._access_token:
                self._request("POST", "/auth/v1/logout", authenticated=True)
        finally:
            self._access_token = None
            self._refresh_token = None
            self._expires_at = 0

    def rpc(self, name, parameters):
        if not name.replace("_", "").isalnum():
            raise ValueError("Nome de função RPC inválido.")
        self._ensure_session()
        return self._request(
            "POST", f"/rest/v1/rpc/{name}", json=parameters, authenticated=True
        )

    def verificar_bucket_r2(self):
        self._ensure_session()
        return self._request(
            "GET", "/functions/v1/arquivos-r2", authenticated=True,
            params={"tipo": "verificar"},
        )

    def enviar_arquivo_r2(self, estabelecimento, tipo, conteudo):
        if tipo not in {"notas", "backup"}:
            raise ValueError("Escolha notas ou backup.")
        estabelecimento = str(UUID(str(estabelecimento)))
        self._ensure_session()
        return self._request(
            "POST", "/functions/v1/arquivos-r2", authenticated=True,
            params={"tipo": tipo, "estabelecimento": estabelecimento},
            data=conteudo,
        )

    def _ensure_session(self):
        if self._expires_at <= self._clock() + 30:
            self.refresh_session()

    def _save_session(self, data):
        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        if not access_token or not refresh_token:
            raise AuthorizationSupabaseError("O serviço não retornou uma sessão válida.")
        self._access_token = access_token
        self._refresh_token = refresh_token
        self._expires_at = self._clock() + int(data.get("expires_in", 3600))

    def _request(self, method, path, *, authenticated=False, **kwargs):
        headers = {
            "apikey": self.config.anon_key,
            "Accept": "application/json",
        }
        if authenticated:
            if not self._access_token:
                raise AuthorizationSupabaseError("Entre novamente para sincronizar.")
            headers["Authorization"] = f"Bearer {self._access_token}"
        try:
            response = self.session.request(
                method,
                self.config.url + path,
                headers=headers,
                timeout=self.config.timeout,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise TransientSupabaseError("Não foi possível conectar ao serviço remoto.") from exc
        if response.status_code in (408, 425, 429) or response.status_code >= 500:
            raise TransientSupabaseError("O serviço remoto está temporariamente indisponível.")
        if response.status_code in (401, 403):
            raise AuthorizationSupabaseError("A sessão não está autorizada. Entre novamente.")
        if path.startswith("/auth/v1/token") and response.status_code == 400:
            raise AuthorizationSupabaseError("Não foi possível validar usuário e senha.")
        if response.status_code == 409:
            body = _json_or_empty(response)
            if body.get("state") == "conflict":
                raise ConflictSupabaseError("A operação exige resolução de conflito.")
            raise RejectedSupabaseError("O serviço recusou uma operação duplicada inconsistente.")
        if not response.ok:
            body = _json_or_empty(response)
            code = body.get("code", "")
            if code in {"42501", "28000"}:
                raise AuthorizationSupabaseError("Seu usuário não tem acesso a esta operação.")
            raise RejectedSupabaseError("O serviço recusou a solicitação.")
        if response.status_code == 204 or not response.content:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise RejectedSupabaseError("O serviço retornou uma resposta inválida.") from exc


def canonical_payload(payload):
    """Serialização estável UTF-8 usada pelo hash que a RPC confere."""
    return json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def quantize_stock_value(value):
    """Regra central aprovada para a escala NUMERIC(20,6): metade para longe de zero."""
    try:
        return Decimal(str(value)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise ValueError("Informe um valor numérico válido.") from None


def build_operation_parameters(
    *, operation_id, establishment_id, device_id, operation_type, entity_id,
    payload, dependencies=(), client_created_at
):
    """Gera argumentos para RPC; aceita payload tipado, nunca DML arbitrário."""
    if not isinstance(payload, dict) or "sql" in payload:
        raise ValueError("Payload SQL local legado não pode ser enviado ao servidor.")
    canonical = canonical_payload(payload)
    return {
        "p_operation_id": str(operation_id),
        "p_establishment_id": str(establishment_id),
        "p_device_id": str(device_id),
        "p_operation_type": str(operation_type),
        "p_entity_id": str(entity_id),
        "p_payload": payload,
        "p_canonical_payload": canonical,
        "p_payload_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "p_dependencies": [str(item) for item in dependencies],
        "p_client_created_at": client_created_at,
    }


def _json_or_empty(response):
    try:
        value = response.json()
    except (ValueError, AttributeError):
        return {}
    return value if isinstance(value, dict) else {}
