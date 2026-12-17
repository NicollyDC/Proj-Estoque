"""Fila local e coordenacao opcional da sincronizacao remota.

O transporte remoto e injetado pelo aplicativo. Sem um transporte configurado,
as operacoes permanecem somente no banco local e nenhuma confirmacao e simulada.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
import json
import re
import sqlite3
import threading
import time
import uuid

from dados.sqlite_local import conectar, transacao


_TABELAS_SINCRONIZAVEIS = {
    "produtos",
    "notas",
    "itens",
    "vinculos",
    "saidas",
    "itens_saida",
    "ajustes_estoque",
    "historico_destinacao",
    "historico_precos_venda",
}

_DML = re.compile(
    r"^\s*(INSERT\s+(?:OR\s+\w+\s+)?INTO|UPDATE|DELETE\s+FROM)\s+[`\"\[]?([\w]+)",
    re.IGNORECASE,
)

_TRANSPORTS = {}
_COORDINATORS = {}
_REGISTRY_LOCK = threading.RLock()


def _agora():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _timestamp(valor):
    if not valor:
        return None
    try:
        return datetime.fromisoformat(valor).timestamp()
    except (TypeError, ValueError, OverflowError):
        return None


@dataclass(frozen=True)
class PendingOperation:
    operation_id: str
    entity: str
    action: str
    payload: dict
    created_at: str


@dataclass(frozen=True)
class SyncStatus:
    state: str
    pending_count: int
    last_sync_at: str | None
    last_error: str | None
    retry_count: int = 0
    next_retry_at: str | None = None
    conflict_count: int = 0


@dataclass(frozen=True)
class SyncConflict:
    """Conflito de negócio confirmado pelo transporte remoto."""

    operation_id: str
    conflict_id: str
    details: dict
    detected_at: str


@dataclass(frozen=True)
class SyncBatchResponse:
    """Resultado individual das operações de um lote remoto."""

    confirmed_operation_ids: tuple[str, ...] = ()
    conflicts: tuple[SyncConflict, ...] = ()


class SyncError(Exception):
    """Falha de sincronizacao que pode ser repetida automaticamente."""


class PermanentSyncError(SyncError):
    """Rejeicao permanente do servidor, que requer correcao/configuracao."""


class SyncTracker:
    """Registra operacoes na mesma conexao SQLite que alterou os dados."""

    def __init__(self, connection, recover_interrupted=True, initialize=True):
        self._connection = connection
        self._listeners = set()
        if not initialize:
            return
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS sync_operations (
                operation_id TEXT PRIMARY KEY,
                entity TEXT NOT NULL,
                action TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'synced'))
            );
            CREATE INDEX IF NOT EXISTS idx_sync_operations_status_created
                ON sync_operations(status, created_at, operation_id);
            CREATE TABLE IF NOT EXISTS sync_metadata (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                state TEXT NOT NULL DEFAULT 'local_only'
                    CHECK (state IN ('local_only', 'pending', 'syncing', 'synced', 'failed')),
                last_sync_at TEXT,
                last_error TEXT
            );
            INSERT OR IGNORE INTO sync_metadata(id, state)
                VALUES (1, 'local_only');
            CREATE TABLE IF NOT EXISTS sync_operation_conflicts (
                operation_id TEXT PRIMARY KEY,
                conflict_id TEXT NOT NULL,
                details TEXT NOT NULL,
                detected_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'conflict'
                    CHECK (status IN ('conflict', 'resolution_pending', 'resolved')),
                resolution_operation_id TEXT,
                resolution TEXT,
                resolved_at TEXT,
                FOREIGN KEY(operation_id) REFERENCES sync_operations(operation_id)
            );
            """
        )
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(sync_metadata)")
        }
        if "retry_count" not in columns:
            connection.execute(
                "ALTER TABLE sync_metadata ADD COLUMN retry_count INTEGER NOT NULL DEFAULT 0"
            )
        if "next_retry_at" not in columns:
            connection.execute(
                "ALTER TABLE sync_metadata ADD COLUMN next_retry_at TEXT"
            )
        if recover_interrupted:
            connection.execute(
                """UPDATE sync_metadata
                   SET state=CASE WHEN EXISTS (
                       SELECT 1 FROM sync_operations o
                       WHERE o.status='pending' AND NOT EXISTS (
                           SELECT 1 FROM sync_operation_conflicts c
                           WHERE c.operation_id=o.operation_id
                       )
                   ) THEN 'pending' ELSE 'local_only' END
                   WHERE state='syncing'"""
            )
        connection.commit()

    def add_listener(self, callback):
        self._listeners.add(callback)
        return lambda: self._listeners.discard(callback)

    def notify_listeners(self):
        for callback in tuple(self._listeners):
            try:
                callback()
            except Exception:
                # Uma falha visual nao deve desfazer uma gravacao no banco.
                continue

    def record_sql(self, sql, parameters=(), result_id=None):
        """Registra DML de negocio na transacao local em andamento."""
        match = _DML.match(sql or "")
        if not match:
            return None
        statement, entity = match.groups()
        entity = entity.lower()
        if entity not in _TABELAS_SINCRONIZAVEIS:
            return None

        action = statement.split()[0].upper()
        operation_id = str(uuid.uuid4())
        normalized_parameters = (
            parameters if isinstance(parameters, dict) else list(parameters or ())
        )
        payload = {
            "sql": sql,
            "parameters": normalized_parameters,
            "result_id": result_id,
        }
        self._connection.execute(
            """INSERT INTO sync_operations
               (operation_id, entity, action, payload, created_at, status)
               VALUES (?, ?, ?, ?, ?, 'pending')""",
            (
                operation_id,
                entity,
                action,
                json.dumps(payload, ensure_ascii=False, default=str),
                _agora(),
            ),
        )
        self._connection.execute(
            """UPDATE sync_metadata
               SET state=CASE WHEN state IN ('syncing', 'failed')
                              THEN state ELSE 'pending' END,
                   last_error=CASE WHEN state='failed' THEN last_error ELSE NULL END
               WHERE id=1"""
        )
        self.notify_listeners()
        return operation_id

    def status(self):
        row = self._connection.execute(
            """SELECT m.state, m.last_sync_at, m.last_error,
                      (SELECT COUNT(*) FROM sync_operations o
                       WHERE o.status='pending' AND NOT EXISTS (
                           SELECT 1 FROM sync_operation_conflicts c
                           WHERE c.operation_id=o.operation_id
                       )),
                      m.retry_count, m.next_retry_at
               FROM sync_metadata m WHERE m.id=1"""
        ).fetchone()
        conflict_count = self._connection.execute(
            """SELECT COUNT(*) FROM sync_operation_conflicts
               WHERE status IN ('conflict', 'resolution_pending')"""
        ).fetchone()[0]
        return SyncStatus(
            state="conflict" if conflict_count else row[0],
            pending_count=int(row[3]),
            last_sync_at=row[1],
            last_error=row[2],
            retry_count=int(row[4]),
            next_retry_at=row[5],
            conflict_count=int(conflict_count),
        )

    def latest_pending_at(self):
        row = self._connection.execute(
            """SELECT created_at FROM sync_operations
               WHERE status='pending' AND NOT EXISTS (
                   SELECT 1 FROM sync_operation_conflicts c
                   WHERE c.operation_id=sync_operations.operation_id
               )
               ORDER BY rowid DESC LIMIT 1"""
        ).fetchone()
        return row[0] if row else None

    def pending_operations(self, limit=None):
        sql = """SELECT operation_id, entity, action, payload, created_at
                 FROM sync_operations o WHERE status='pending'
                 AND NOT EXISTS (
                     SELECT 1 FROM sync_operation_conflicts c
                     WHERE c.operation_id=o.operation_id
                 )
                 ORDER BY rowid"""
        params = ()
        if limit is not None:
            sql += " LIMIT ?"
            params = (max(0, int(limit)),)
        rows = self._connection.execute(sql, params).fetchall()
        return [
            PendingOperation(
                operation_id=row[0],
                entity=row[1],
                action=row[2],
                payload=json.loads(row[3]),
                created_at=row[4],
            )
            for row in rows
        ]

    def _exigir_conexao_livre(self):
        if self._connection.in_transaction:
            raise RuntimeError("Conclua a transação local antes de atualizar a sincronização.")

    def start_sync(self, limit=None):
        """Marca tentativa ativa sem remover nem confirmar operacoes."""
        self._exigir_conexao_livre()
        if not self.status().pending_count:
            return []
        with transacao(self._connection):
            self._connection.execute(
                "UPDATE sync_metadata SET state='syncing', last_error=NULL WHERE id=1"
            )
        self.notify_listeners()
        return self.pending_operations(limit)

    def mark_synced(self, operation_ids):
        """Confirma somente IDs retornados pelo transporte remoto."""
        self.apply_sync_response(operation_ids)

    def conflicts(self, include_resolved=False):
        """Retorna conflitos persistidos sem alterar o estado da fila."""
        where = "" if include_resolved else "WHERE status != 'resolved'"
        rows = self._connection.execute(
            f"""SELECT operation_id, conflict_id, details, detected_at, status,
                       resolution_operation_id, resolution, resolved_at
                FROM sync_operation_conflicts {where}
                ORDER BY detected_at, rowid"""
        ).fetchall()
        return [
            {
                "operation_id": row[0],
                "conflict_id": row[1],
                "details": json.loads(row[2]),
                "detected_at": row[3],
                "status": row[4],
                "resolution_operation_id": row[5],
                "resolution": json.loads(row[6]) if row[6] else None,
                "resolved_at": row[7],
            }
            for row in rows
        ]

    def register_conflict_resolution(
        self, operation_id, decision, user_id, device_id, reason, details=None
    ):
        """Enfileira uma decisão explícita sem alterar ou apagar a saída original.

        A autorização efetiva e a aplicação da decisão pertencem ao servidor.
        """
        self._exigir_conexao_livre()
        allowed = {
            "confirm_negative",
            "correct_quantity",
            "restock_and_recheck",
            "cancel",
        }
        if decision not in allowed:
            raise ValueError("Decisão de resolução desconhecida.")
        if not str(user_id or "").strip() or not str(device_id or "").strip():
            raise ValueError("A resolução exige usuário e dispositivo identificados.")
        if not str(reason or "").strip():
            raise ValueError("Informe o motivo da resolução.")

        details = dict(details or {})
        if decision == "correct_quantity":
            try:
                quantity = float(details["authorized_quantity"])
            except (KeyError, TypeError, ValueError):
                raise ValueError("Informe a quantidade autorizada.") from None
            if quantity < 0 or quantity != quantity or quantity == float("inf"):
                raise ValueError("A quantidade autorizada deve ser válida e não negativa.")

        resolution = {
            "decision": decision,
            "user_id": str(user_id).strip(),
            "device_id": str(device_id).strip(),
            "reason": str(reason).strip(),
            "details": details,
        }
        serialized_resolution = json.dumps(
            resolution, ensure_ascii=False, sort_keys=True, default=str
        )

        try:
            conflict = self._connection.execute(
                """SELECT status, resolution_operation_id, resolution
                   FROM sync_operation_conflicts WHERE operation_id=?""",
                (operation_id,),
            ).fetchone()
            if not conflict:
                raise ValueError("O conflito informado não foi encontrado.")
            if conflict[0] == "resolution_pending":
                if conflict[2] == serialized_resolution:
                    return conflict[1]
                raise ValueError("Este conflito já possui uma resolução pendente.")
            if conflict[0] != "conflict":
                raise ValueError("Este conflito já foi resolvido.")

            resolution_operation_id = str(uuid.uuid4())
            payload = {
                "type": "stock.conflict_resolution",
                "original_operation_id": operation_id,
                **resolution,
            }
            self._connection.execute(
                """INSERT INTO sync_operations
                   (operation_id, entity, action, payload, created_at, status)
                   VALUES (?, 'stock_conflicts', 'RESOLVE', ?, ?, 'pending')""",
                (
                    resolution_operation_id,
                    json.dumps(payload, ensure_ascii=False, sort_keys=True),
                    _agora(),
                ),
            )
            self._connection.execute(
                """UPDATE sync_operation_conflicts
                   SET status='resolution_pending', resolution_operation_id=?,
                       resolution=? WHERE operation_id=? AND status='conflict'""",
                (resolution_operation_id, serialized_resolution, operation_id),
            )
            self._connection.execute(
                "UPDATE sync_metadata SET state='pending', last_error=NULL WHERE id=1"
            )
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
        self.notify_listeners()
        return resolution_operation_id

    def apply_sync_response(self, confirmed_operation_ids=(), conflicts=()):
        """Persiste confirmações e conflitos; conflitos não voltam à fila de envio."""
        self._exigir_conexao_livre()
        ids = tuple(dict.fromkeys(confirmed_operation_ids or ()))
        conflicts = tuple(conflicts or ())
        if not ids and not conflicts:
            return

        try:
            for conflict in conflicts:
                if not isinstance(conflict, SyncConflict):
                    raise SyncError("O servidor retornou um conflito inválido.")
                existing = self._connection.execute(
                    """SELECT conflict_id, details, detected_at
                       FROM sync_operation_conflicts
                       WHERE operation_id=?""",
                    (conflict.operation_id,),
                ).fetchone()
                serialized = json.dumps(
                    conflict.details, ensure_ascii=False, sort_keys=True, default=str
                )
                if existing:
                    if (
                        existing[0] != conflict.conflict_id
                        or existing[1] != serialized
                        or existing[2] != conflict.detected_at
                    ):
                        raise SyncError(
                            "O servidor alterou os dados de um conflito já registrado."
                        )
                    continue
                operation_exists = self._connection.execute(
                    """SELECT 1 FROM sync_operations
                       WHERE operation_id=? AND status='pending'""",
                    (conflict.operation_id,),
                ).fetchone()
                if not operation_exists:
                    raise SyncError(
                        "O servidor retornou conflito para uma operacao desconhecida."
                    )
                self._connection.execute(
                    """INSERT INTO sync_operation_conflicts
                       (operation_id, conflict_id, details, detected_at)
                       VALUES (?, ?, ?, ?)""",
                    (
                        conflict.operation_id,
                        conflict.conflict_id,
                        serialized,
                        conflict.detected_at,
                    ),
                )

            if ids:
                placeholders = ",".join("?" for _ in ids)
                self._connection.execute(
                    f"""UPDATE sync_operations SET status='synced'
                        WHERE status='pending' AND operation_id IN ({placeholders})
                          AND NOT EXISTS (
                              SELECT 1 FROM sync_operation_conflicts c
                              WHERE c.operation_id=sync_operations.operation_id
                          )""",
                    ids,
                )
                self._connection.execute(
                    f"""UPDATE sync_operation_conflicts
                        SET status='resolved', resolved_at=?
                        WHERE status='resolution_pending'
                          AND resolution_operation_id IN ({placeholders})""",
                    (_agora(), *ids),
                )

            pending = self._connection.execute(
                """SELECT COUNT(*) FROM sync_operations o
                   WHERE o.status='pending' AND NOT EXISTS (
                       SELECT 1 FROM sync_operation_conflicts c
                       WHERE c.operation_id=o.operation_id
                   )"""
            ).fetchone()[0]
            if pending:
                self._connection.execute(
                    "UPDATE sync_metadata SET state='pending', last_error=NULL WHERE id=1"
                )
            elif conflicts:
                synced = self._connection.execute(
                    "SELECT COUNT(*) FROM sync_operations WHERE status='synced'"
                ).fetchone()[0]
                self._connection.execute(
                    """UPDATE sync_metadata
                       SET state=?, last_error=NULL, retry_count=0,
                           next_retry_at=NULL WHERE id=1""",
                    ("synced" if synced else "local_only",),
                )
            elif ids:
                self._connection.execute(
                    """UPDATE sync_metadata
                       SET state='synced', last_sync_at=?, last_error=NULL,
                           retry_count=0, next_retry_at=NULL WHERE id=1""",
                    (_agora(),),
                )
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise
        self.notify_listeners()

    def mark_failed(self, error, retry_after_seconds=None):
        """Preserva a fila e persiste o proximo horario para falhas temporarias."""
        self._exigir_conexao_livre()
        current = self.status().retry_count
        if retry_after_seconds is None:
            retry_count = current
            next_retry_at = None
        else:
            retry_count = current + 1
            next_retry_at = (
                datetime.now().astimezone()
                + timedelta(seconds=max(0, retry_after_seconds))
            ).isoformat(timespec="seconds")
        with transacao(self._connection):
            self._connection.execute(
                """UPDATE sync_metadata
                   SET state='failed', last_error=?, retry_count=?, next_retry_at=?
                   WHERE id=1""",
                (str(error), retry_count, next_retry_at),
            )
        self.notify_listeners()


class SyncCoordinator:
    """Agenda e executa sincronizacao com agendador injetado na thread proprietária.

    O transporte e um callable: ``transport(tenant, operations, timeout)``.
    Ele deve processar a lista na ordem recebida, usar operation_id como
    chave de idempotencia e retornar somente IDs confirmados pelo servidor.
    O servidor ainda precisa
    autenticar e autorizar o estabelecimento; o campo tenant nao e prova
    de autorizacao.
    """

    def __init__(
        self,
        scheduler,
        tracker,
        database_path,
        tenant,
        transport=None,
        quiet_seconds=30 * 60,
        retry_base_seconds=60,
        retry_max_seconds=60 * 60,
        request_timeout=5,
        batch_size=100,
        poll_milliseconds=100,
    ):
        if tenant not in {"hotel", "restaurante"}:
            raise ValueError("Contexto de sincronização desconhecido.")
        self.scheduler = scheduler
        self.tracker = tracker
        self.database_path = str(database_path)
        self.tenant = tenant
        self.transport = transport
        self.quiet_seconds = quiet_seconds
        self.retry_base_seconds = retry_base_seconds
        self.retry_max_seconds = retry_max_seconds
        self.request_timeout = request_timeout
        self.batch_size = batch_size
        self.poll_milliseconds = poll_milliseconds
        self._lock = threading.RLock()
        self._generation = 0
        self._in_flight = False
        self._thread = None
        self._result = None
        self._timer_id = None
        self._poll_id = None
        self._closed = False
        self._allow_permanent_retry = False
        self._startup_attempt_pending = False
        self._unsubscribe = tracker.add_listener(self._queue_changed)
        if self.transport is not None and tracker.status().pending_count:
            self._schedule_startup_attempt()

    def set_transport(self, transport):
        """Conecta un adaptador real cuando la infraestructura este lista."""
        with self._lock:
            self.transport = transport
            if transport is None or self._closed:
                self._cancel_timer()
                return
            self._allow_permanent_retry = True
        if self.tracker.status().pending_count:
            # Pendencias encontradas al conectar/iniciar tentam sincronizar ja.
            self._startup_attempt_pending = True
            self._schedule(0)

    def _schedule_startup_attempt(self):
        self._startup_attempt_pending = True
        status = self.tracker.status()
        retry_at = _timestamp(status.next_retry_at)
        delay = max(0, retry_at - time.time()) if retry_at else 0
        self._schedule(delay)

    def _queue_changed(self):
        with self._lock:
            self._generation += 1
            transport_available = self.transport is not None
            closed = self._closed
        if transport_available and not closed:
            self._schedule(self.quiet_seconds)

    def _cancel_timer(self):
        if self._timer_id is not None:
            try:
                self.scheduler.cancel(self._timer_id)
            except Exception:
                pass
            self._timer_id = None

    def _schedule(self, seconds):
        with self._lock:
            if self._closed or self.transport is None:
                return
            self._cancel_timer()
            try:
                self._timer_id = self.scheduler.call_later_ms(
                    max(0, int(seconds * 1000)), self._due
                )
            except Exception:
                self._timer_id = None

    def _due(self):
        self._timer_id = None
        with self._lock:
            if self._closed or self.transport is None:
                return
            if self._in_flight:
                return
        status = self.tracker.status()
        if not status.pending_count:
            return
        if status.state == "failed" and not status.next_retry_at:
            # Erro permanente: aguarda acao/configuracao explicita.
            with self._lock:
                if not self._allow_permanent_retry:
                    return
                self._allow_permanent_retry = False
        if self._startup_attempt_pending:
            retry_due = _timestamp(status.next_retry_at)
            if retry_due and retry_due > time.time():
                self._schedule(retry_due - time.time())
                return
            self._startup_attempt_pending = False
            self._start_attempt()
            return
        latest = _timestamp(self.tracker.latest_pending_at())
        quiet_due = (latest + self.quiet_seconds) if latest else time.time()
        retry_due = _timestamp(status.next_retry_at) or 0
        due_at = max(quiet_due, retry_due)
        remaining = due_at - time.time()
        if remaining > 0:
            self._schedule(remaining)
            return
        self._start_attempt()

    def request_sync(self):
        """Solicita tentativa imediata, por exemplo durante o fechamento."""
        return self._start_attempt(force=True)

    def _start_attempt(self, force=False):
        with self._lock:
            if self._closed and not force:
                return False
            if self._in_flight or self.transport is None:
                return False
            transport = self.transport
            self._cancel_timer()
            batch = self.tracker.start_sync(self.batch_size)
            if not batch:
                return False
            batch = batch[: self.batch_size]
            generation = self._generation
            self._in_flight = True
            self._result = None
            self._thread = threading.Thread(
                target=self._send_batch,
                args=(transport, batch),
                name=f"sync-{self.tenant}",
                daemon=True,
            )
            try:
                self._thread.start()
            except Exception as error:
                self._in_flight = False
                self.tracker.mark_failed(
                    "Falha ao iniciar a tarefa de sincronizacao.",
                    retry_after_seconds=self._next_retry_delay(),
                )
                self._schedule_from_status()
                return False
            self._generation_at_start = generation
            self._schedule_poll()
            return True

    def _send_batch(self, transport, batch):
        connection = None
        worker_tracker = None
        try:
            connection = conectar(
                self.database_path, timeout=self.request_timeout
            )
            worker_tracker = SyncTracker(connection, initialize=False)
            expected = {operation.operation_id for operation in batch}
            response = transport(self.tenant, batch, self.request_timeout)
            if response is None or isinstance(response, (str, bytes)):
                raise SyncError("O servidor nao retornou uma confirmacao valida.")
            if isinstance(response, SyncBatchResponse):
                confirmed = tuple(dict.fromkeys(response.confirmed_operation_ids))
                conflicts = tuple(response.conflicts)
            else:
                # Compatibilidade temporaria com transportes antigos que retornam IDs.
                confirmed = tuple(dict.fromkeys(response))
                conflicts = ()
            conflict_ids = tuple(conflict.operation_id for conflict in conflicts)
            classified = set(confirmed) | set(conflict_ids)
            if (
                not set(confirmed).issubset(expected)
                or not set(conflict_ids).issubset(expected)
                or set(confirmed).intersection(conflict_ids)
            ):
                raise SyncError("O servidor retornou resultados para operacoes inesperadas.")
            if not classified:
                raise SyncError("O servidor nao confirmou nenhuma operacao enviada.")
            worker_tracker.apply_sync_response(confirmed, conflicts)
            if classified != expected:
                raise SyncError("O servidor confirmou apenas parte das operacoes.")
            self._result = (True, None, True)
        except PermanentSyncError:
            message = (
                "O servidor rejeitou permanentemente uma operacao. "
                "Revise as configuracoes de acesso."
            )
            if worker_tracker is not None:
                try:
                    worker_tracker.mark_failed(message)
                except sqlite3.Error:
                    worker_tracker = None
            self._result = (False, "permanent", worker_tracker is not None)
        except Exception as error:
            if worker_tracker is not None:
                # Nao persiste corpo de resposta, URL ou dados da operacao.
                kind = type(error).__name__
                message = (
                    f"Falha temporaria de comunicacao ({kind}). "
                    "As alteracoes continuam pendentes."
                )
                try:
                    worker_tracker.mark_failed(
                        message,
                        retry_after_seconds=self._next_retry_delay(worker_tracker),
                    )
                except sqlite3.Error:
                    worker_tracker = None
            self._result = (False, "transient", worker_tracker is not None)
        finally:
            if connection is not None:
                connection.close()

    def _next_retry_delay(self, tracker=None):
        tracker = tracker or self.tracker
        retry_count = tracker.status().retry_count
        return min(
            self.retry_max_seconds,
            self.retry_base_seconds * (2 ** min(retry_count, 20)),
        )

    def _schedule_poll(self):
        with self._lock:
            if self._closed:
                return
            try:
                self._poll_id = self.scheduler.call_later_ms(
                    self.poll_milliseconds, self._poll_worker
                )
            except Exception:
                self._poll_id = None

    def _poll_worker(self):
        self._poll_id = None
        with self._lock:
            thread = self._thread
        if thread is not None and thread.is_alive():
            self._schedule_poll()
            return
        with self._lock:
            self._in_flight = False
            result = self._result
            self._thread = None
        self.tracker.notify_listeners()
        if result and result[0]:
            status = self.tracker.status()
            if status.pending_count:
                if self._generation != getattr(self, "_generation_at_start", -1):
                    self._schedule(self._remaining_quiet_time())
                else:
                    # Continua com o proximo lote dentro da mesma sessao.
                    self._schedule(0)
        elif result and not result[2]:
            if result[1] == "permanent":
                self.tracker.mark_failed(
                    "O servidor rejeitou permanentemente uma operacao. "
                    "Revise as configuracoes de acesso."
                )
            else:
                self.tracker.mark_failed(
                    "Falha temporaria ao acessar a fila local de sincronizacao.",
                    retry_after_seconds=self._next_retry_delay(),
                )
                self._schedule_from_status()
        elif result and result[1] == "transient":
            self._schedule_from_status()

    def _remaining_quiet_time(self):
        latest = _timestamp(self.tracker.latest_pending_at())
        if latest is None:
            return 0
        return max(0, latest + self.quiet_seconds - time.time())

    def _schedule_from_status(self):
        status = self.tracker.status()
        if not status.pending_count:
            return
        retry = _timestamp(status.next_retry_at)
        quiet = _timestamp(self.tracker.latest_pending_at())
        due_at = max(
            retry or 0,
            (quiet + self.quiet_seconds) if quiet else 0,
        )
        self._schedule(max(0, due_at - time.time()))

    def shutdown(self, timeout=4):
        """Cancela agendamentos e tenta enviar pendencias com prazo limitado."""
        with self._lock:
            self._closed = True
            self._cancel_timer()
            if self._poll_id is not None:
                try:
                    self.scheduler.cancel(self._poll_id)
                except Exception:
                    pass
                self._poll_id = None
            thread = self._thread
            in_flight = self._in_flight
        if (
            timeout > 0
            and not in_flight
            and self.transport is not None
            and self.tracker.status().pending_count
        ):
            # Permite que a solicitacao de fechamento ignore o periodo de silencio.
            with self._lock:
                self._closed = False
            self.request_sync()
            with self._lock:
                self._closed = True
                thread = self._thread
        if thread is not None:
            thread.join(max(0, timeout))
        self._unsubscribe()
        return not (thread is not None and thread.is_alive())


def configure_sync_transport(tenant, transport):
    """Registra um adaptador remoto explicitamente configurado pelo app."""
    if tenant not in {"hotel", "restaurante"}:
        raise ValueError("Contexto de sincronização desconhecido.")
    if transport is not None and not callable(transport):
        raise TypeError("O transporte deve ser uma funcao ou callable.")
    with _REGISTRY_LOCK:
        _TRANSPORTS[tenant] = transport
        coordinators = [c for c in _COORDINATORS.values() if c.tenant == tenant]
    for coordinator in coordinators:
        coordinator.set_transport(transport)


def get_sync_coordinator(scheduler, tracker, database_path, tenant):
    key = (tenant, str(database_path), id(tracker))
    with _REGISTRY_LOCK:
        coordinator = _COORDINATORS.get(key)
        if coordinator is None:
            coordinator = SyncCoordinator(
                scheduler,
                tracker,
                database_path,
                tenant,
                transport=_TRANSPORTS.get(tenant),
            )
            _COORDINATORS[key] = coordinator
        return coordinator


def shutdown_coordinators(timeout=4):
    """Tenta fechar todas as filas dentro de um unico limite total."""
    with _REGISTRY_LOCK:
        coordinators = list(_COORDINATORS.values())
        _COORDINATORS.clear()
    deadline = time.monotonic() + max(0, timeout)
    results = []
    for coordinator in coordinators:
        results.append(coordinator.shutdown(max(0, deadline - time.monotonic())))
    return all(results)
