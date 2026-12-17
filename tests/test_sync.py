import sqlite3
import tempfile
import time
import unittest
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from dados.sync import (
    PermanentSyncError,
    SyncError,
    SyncCoordinator,
    SyncBatchResponse,
    SyncConflict,
    SyncTracker,
)


class FakeRoot:
    def __init__(self):
        self._next_id = 0
        self.callbacks = {}
        self.cancelled = set()

    def call_later_ms(self, milliseconds, callback):
        self._next_id += 1
        self.callbacks[self._next_id] = (milliseconds, callback)
        return self._next_id

    def cancel(self, callback_id):
        self.cancelled.add(callback_id)

    def run(self, callback_id):
        if callback_id in self.cancelled:
            return
        _milliseconds, callback = self.callbacks.pop(callback_id)
        callback()

    def latest_active(self):
        return next(
            (key for key in reversed(self.callbacks) if key not in self.cancelled),
            None,
        )


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(
            dir=Path(__file__).resolve().parents[1]
        )
        self.addCleanup(self.temp_dir.cleanup)
        self.connections = []
        self.addCleanup(self.close_connections)

    def database(self, filename="local.db"):
        path = Path(self.temp_dir.name) / filename
        connection = sqlite3.connect(path, timeout=2)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS produtos(id INTEGER PRIMARY KEY, nome TEXT)"
        )
        connection.commit()
        self.connections.append(connection)
        return path, connection, SyncTracker(connection)

    def add_product(self, connection, tracker, name):
        cursor = connection.execute("INSERT INTO produtos(nome) VALUES (?)", (name,))
        operation_id = tracker.record_sql(
            "INSERT INTO produtos(nome) VALUES (?)", (name,), cursor.lastrowid
        )
        connection.commit()
        return operation_id

    def add_stock_issue(self, connection, tracker):
        connection.executescript(
            """
            CREATE TABLE saidas(
                id INTEGER PRIMARY KEY, responsavel TEXT, tipo TEXT, data_hora TEXT
            );
            CREATE TABLE itens_saida(
                id INTEGER PRIMARY KEY, saida_id INTEGER, produto_id INTEGER,
                qtd REAL, valor_unit REAL, subtotal REAL
            );
            """
        )
        product = connection.execute(
            "INSERT INTO produtos(nome) VALUES ('arroz')"
        )
        product_id = product.lastrowid
        header = connection.execute(
            "INSERT INTO saidas(responsavel, tipo, data_hora) VALUES (?, ?, ?)",
            ("Usuário de teste", "uso e consumo", "2026-10-30T12:00:00-03:00"),
        )
        sale_id = header.lastrowid
        header_operation_id = tracker.record_sql(
            "INSERT INTO saidas(responsavel, tipo, data_hora) VALUES (?, ?, ?)",
            ("Usuário de teste", "uso e consumo", "2026-10-30T12:00:00-03:00"),
            sale_id,
        )
        item = connection.execute(
            """INSERT INTO itens_saida
               (saida_id, produto_id, qtd, valor_unit, subtotal)
               VALUES (?, ?, ?, ?, ?)""",
            (sale_id, product_id, 4, 10, 40),
        )
        item_operation_id = tracker.record_sql(
            """INSERT INTO itens_saida
               (saida_id, produto_id, qtd, valor_unit, subtotal)
               VALUES (?, ?, ?, ?, ?)""",
            (sale_id, product_id, 4, 10, 40),
            item.lastrowid,
        )
        connection.commit()
        return sale_id, item.lastrowid, header_operation_id, item_operation_id

    def close_connections(self):
        for connection in self.connections:
            connection.close()

    @staticmethod
    def stop_coordinator(coordinator):
        coordinator.set_transport(None)
        coordinator.shutdown(0)

    def test_data_and_queue_share_the_same_transaction(self):
        path, connection, tracker = self.database()
        connection.execute("BEGIN")
        cursor = connection.execute("INSERT INTO produtos(nome) VALUES ('arroz')")
        tracker.record_sql(
            "INSERT INTO produtos(nome) VALUES (?)", ("arroz",), cursor.lastrowid
        )
        connection.rollback()
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM produtos").fetchone()[0], 0)
        self.assertEqual(tracker.status().pending_count, 0)

        self.add_product(connection, tracker, "arroz")
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM produtos").fetchone()[0], 1)
        self.assertEqual(tracker.status().pending_count, 1)

    def test_new_operation_resets_the_quiet_window(self):
        _path, connection, tracker = self.database()
        root = FakeRoot()
        coordinator = SyncCoordinator(
            root,
            tracker,
            _path,
            "hotel",
            transport=lambda _tenant, operations, _timeout: [
                operation.operation_id for operation in operations
            ],
            quiet_seconds=1800,
        )
        self.addCleanup(self.stop_coordinator, coordinator)
        self.add_product(connection, tracker, "arroz")
        first_timer = root.latest_active()
        self.assertEqual(root.callbacks[first_timer][0], 1_800_000)

        self.add_product(connection, tracker, "feijao")
        second_timer = root.latest_active()
        self.assertNotEqual(first_timer, second_timer)
        self.assertIn(first_timer, root.cancelled)
        self.assertEqual(root.callbacks[second_timer][0], 1_800_000)

        past = (datetime.now().astimezone() - timedelta(minutes=31)).isoformat(
            timespec="seconds"
        )
        connection.execute(
            "UPDATE sync_operations SET created_at=? WHERE status='pending'", (past,)
        )
        connection.commit()
        root.run(second_timer)
        coordinator._thread.join(2)
        coordinator._poll_worker()
        self.assertEqual(tracker.status().state, "synced")

    def test_only_confirmed_ids_are_marked_synced(self):
        path, connection, tracker = self.database()
        first = self.add_product(connection, tracker, "arroz")
        second = self.add_product(connection, tracker, "feijao")
        root = FakeRoot()
        received = []

        def transport(tenant, operations, timeout):
            received.append((tenant, [op.operation_id for op in operations], timeout))
            return [first]

        coordinator = SyncCoordinator(
            root, tracker, path, "hotel", transport=transport,
            quiet_seconds=0, retry_base_seconds=60,
        )
        self.addCleanup(self.stop_coordinator, coordinator)
        timer = root.latest_active()
        root.run(timer)
        coordinator._thread.join(2)
        coordinator._poll_worker()

        rows = connection.execute(
            "SELECT operation_id, status FROM sync_operations ORDER BY rowid"
        ).fetchall()
        self.assertEqual(rows, [(first, "synced"), (second, "pending")])
        self.assertEqual(received[0][0], "hotel")
        self.assertEqual(received[0][1], [first, second])
        self.assertEqual(tracker.status().state, "failed")
        self.assertEqual(tracker.status().pending_count, 1)

    def test_network_failure_keeps_ids_for_safe_retries(self):
        path, connection, tracker = self.database()
        operation_id = self.add_product(connection, tracker, "arroz")
        root = FakeRoot()

        def transport(*_args):
            raise TimeoutError("endpoint/token secret should not be stored")

        coordinator = SyncCoordinator(
            root, tracker, path, "restaurante", transport=transport,
            quiet_seconds=0, retry_base_seconds=10,
        )
        self.addCleanup(self.stop_coordinator, coordinator)
        root.run(root.latest_active())
        coordinator._thread.join(2)
        coordinator._poll_worker()

        status = tracker.status()
        self.assertEqual(status.state, "failed")
        self.assertEqual(status.pending_count, 1)
        self.assertEqual(status.retry_count, 1)
        self.assertIsNotNone(status.next_retry_at)
        self.assertEqual(tracker.pending_operations()[0].operation_id, operation_id)
        self.assertNotIn("secret", status.last_error)
        reopened = SyncTracker(connection)
        self.assertEqual(reopened.status().retry_count, 1)
        self.assertEqual(reopened.status().next_retry_at, status.next_retry_at)

    def test_unknown_confirmation_cannot_mark_queue_synced(self):
        _path, connection, tracker = self.database()
        self.add_product(connection, tracker, "arroz")
        tracker.mark_synced(["not-a-pending-operation"])
        self.assertEqual(tracker.status().state, "pending")
        self.assertEqual(tracker.status().pending_count, 1)

    def test_conflict_is_persisted_and_excluded_from_automatic_retries(self):
        path, connection, tracker = self.database()
        operation_id = self.add_product(connection, tracker, "arroz")
        conflict = SyncConflict(
            operation_id=operation_id,
            conflict_id="conflict-1",
            details={
                "kind": "insufficient_stock",
                "product_name": "Arroz",
                "requested_quantity": 4,
                "available_quantity": 2,
                "device_id": "device-1",
                "tenant_id": "hotel",
            },
            detected_at="2026-10-28T12:00:00-03:00",
        )

        tracker.apply_sync_response(conflicts=[conflict])

        self.assertEqual(tracker.status().state, "conflict")
        self.assertEqual(tracker.status().pending_count, 0)
        self.assertEqual(tracker.status().conflict_count, 1)
        self.assertEqual(tracker.pending_operations(), [])
        self.assertEqual(
            connection.execute(
                "SELECT status FROM sync_operations WHERE operation_id=?",
                (operation_id,),
            ).fetchone()[0],
            "pending",
        )
        self.assertEqual(tracker.conflicts()[0]["operation_id"], operation_id)
        self.assertEqual(
            tracker.conflicts()[0]["details"]["available_quantity"], 2
        )

        connection.close()
        reopened_connection = sqlite3.connect(path, timeout=2)
        self.connections.append(reopened_connection)
        reopened = SyncTracker(reopened_connection)
        self.assertEqual(reopened.status().conflict_count, 1)
        self.assertEqual(reopened.pending_operations(), [])

    def test_offline_stock_issue_and_history_survive_conflict_and_database_restart(self):
        path, connection, tracker = self.database()
        sale_id, item_id, _header_operation_id, item_operation_id = self.add_stock_issue(
            connection, tracker
        )
        tracker.apply_sync_response(conflicts=[
            SyncConflict(
                item_operation_id,
                "stock-conflict-1",
                {
                    "kind": "insufficient_stock",
                    "product_name": "Arroz",
                    "requested_quantity": 4,
                    "available_quantity": 2,
                    "detected_at": "2026-10-30T12:01:00-03:00",
                },
                "2026-10-30T12:01:00-03:00",
            )
        ])

        connection.close()
        reopened_connection = sqlite3.connect(path, timeout=2)
        self.connections.append(reopened_connection)
        reopened = SyncTracker(reopened_connection)

        self.assertEqual(
            reopened_connection.execute(
                "SELECT id, responsavel FROM saidas WHERE id=?", (sale_id,)
            ).fetchone(),
            (sale_id, "Usuário de teste"),
        )
        self.assertEqual(
            reopened_connection.execute(
                "SELECT id, qtd, subtotal FROM itens_saida WHERE id=?", (item_id,)
            ).fetchone(),
            (item_id, 4.0, 40.0),
        )
        self.assertEqual(reopened.conflicts()[0]["operation_id"], item_operation_id)
        self.assertEqual(reopened.status().conflict_count, 1)

    def test_conflicted_operation_is_not_sent_while_other_operations_continue(self):
        path, connection, tracker = self.database()
        conflicted_id = self.add_product(connection, tracker, "arroz")
        other_id = self.add_product(connection, tracker, "feijao")
        tracker.apply_sync_response(conflicts=[
            SyncConflict(
                conflicted_id,
                "conflict-1",
                {"kind": "insufficient_stock", "available_quantity": 0},
                "2026-10-30T12:00:00-03:00",
            )
        ])
        root = FakeRoot()
        sent_batches = []

        def transport(_tenant, operations, _timeout):
            sent = [operation.operation_id for operation in operations]
            sent_batches.append(sent)
            return sent

        coordinator = SyncCoordinator(
            root, tracker, path, "hotel", transport=transport, quiet_seconds=0
        )
        self.addCleanup(self.stop_coordinator, coordinator)

        root.run(root.latest_active())
        coordinator._thread.join(2)
        coordinator._poll_worker()

        self.assertEqual(sent_batches, [[other_id]])
        self.assertEqual(tracker.conflicts()[0]["operation_id"], conflicted_id)
        self.assertEqual(tracker.status().conflict_count, 1)

    def test_same_conflict_response_is_idempotent_and_changed_content_is_rejected(self):
        _path, _connection, tracker = self.database()
        operation_id = self.add_product(_connection, tracker, "arroz")
        conflict = SyncConflict(
            operation_id,
            "conflict-1",
            {"kind": "insufficient_stock", "available_quantity": 2},
            "2026-10-28T12:00:00-03:00",
        )

        tracker.apply_sync_response(conflicts=[conflict])
        tracker.apply_sync_response(conflicts=[conflict])
        self.assertEqual(len(tracker.conflicts()), 1)

        changed = SyncConflict(
            operation_id,
            "conflict-1",
            {"kind": "insufficient_stock", "available_quantity": 3},
            "2026-10-28T12:00:00-03:00",
        )
        with self.assertRaises(SyncError):
            tracker.apply_sync_response(conflicts=[changed])
        self.assertEqual(len(tracker.conflicts()), 1)

    def test_resolution_is_queued_once_and_original_stays_in_history(self):
        _path, connection, tracker = self.database()
        original_id = self.add_product(connection, tracker, "arroz")
        tracker.apply_sync_response(conflicts=[
            SyncConflict(
                original_id,
                "conflict-1",
                {"kind": "insufficient_stock", "available_quantity": 2},
                "2026-10-28T12:00:00-03:00",
            )
        ])

        resolution_id = tracker.register_conflict_resolution(
            original_id,
            "correct_quantity",
            user_id="user-1",
            device_id="device-1",
            reason="Quantidade conferida com o responsável.",
            details={"authorized_quantity": 2},
        )
        repeated_id = tracker.register_conflict_resolution(
            original_id,
            "correct_quantity",
            user_id="user-1",
            device_id="device-1",
            reason="Quantidade conferida com o responsável.",
            details={"authorized_quantity": 2},
        )
        self.assertEqual(repeated_id, resolution_id)
        self.assertNotEqual(resolution_id, original_id)
        self.assertEqual(uuid.UUID(resolution_id).version, 4)
        self.assertEqual(tracker.status().conflict_count, 1)
        self.assertEqual(tracker.status().pending_count, 1)
        resolution_op = tracker.pending_operations()[0]
        self.assertEqual(resolution_op.operation_id, resolution_id)
        self.assertEqual(resolution_op.payload["original_operation_id"], original_id)
        self.assertEqual(tracker.conflicts()[0]["status"], "resolution_pending")

        tracker.apply_sync_response([resolution_id])
        self.assertEqual(tracker.status().conflict_count, 0)
        self.assertEqual(tracker.pending_operations(), [])
        self.assertEqual(tracker.conflicts(include_resolved=True)[0]["status"], "resolved")
        statuses = dict(connection.execute(
            "SELECT operation_id, status FROM sync_operations"
        ).fetchall())
        self.assertEqual(statuses[original_id], "pending")
        self.assertEqual(statuses[resolution_id], "synced")

    def test_resolution_timeout_recovers_and_retries_same_id_without_duplicate_effect(self):
        path, connection, tracker = self.database()
        sale_id, item_id, header_operation_id, original_id = self.add_stock_issue(
            connection, tracker
        )
        tracker.mark_synced([header_operation_id])
        tracker.apply_sync_response(conflicts=[
            SyncConflict(
                original_id,
                "conflict-1",
                {
                    "kind": "insufficient_stock",
                    "product_name": "Arroz",
                    "requested_quantity": 4,
                    "available_quantity": 2,
                },
                "2026-10-30T12:00:00-03:00",
            )
        ])
        resolution_id = tracker.register_conflict_resolution(
            original_id,
            "correct_quantity",
            user_id="user-1",
            device_id="device-1",
            reason="Quantidade autorizada após conferência.",
            details={"authorized_quantity": 2},
        )

        attempts = []
        server_processed = set()
        server_application_count = 0

        def transport_with_lost_response(_tenant, operations, _timeout):
            nonlocal server_application_count
            sent_ids = [operation.operation_id for operation in operations]
            attempts.extend(sent_ids)
            for operation_id in sent_ids:
                if operation_id not in server_processed:
                    server_processed.add(operation_id)
                    server_application_count += 1
                    # Simula o servidor já ter confirmado internamente antes do timeout.
                    raise TimeoutError("resposta perdida depois do processamento")
            return sent_ids

        first_root = FakeRoot()
        first_coordinator = SyncCoordinator(
            first_root,
            tracker,
            path,
            "hotel",
            transport=transport_with_lost_response,
            quiet_seconds=0,
            retry_base_seconds=1,
        )
        self.addCleanup(self.stop_coordinator, first_coordinator)
        first_root.run(first_root.latest_active())
        first_coordinator._thread.join(2)
        first_coordinator._poll_worker()

        self.assertEqual(attempts, [resolution_id])
        self.assertEqual(server_application_count, 1)
        self.assertEqual(tracker.status().pending_count, 1)
        self.assertEqual(tracker.conflicts()[0]["status"], "resolution_pending")

        first_coordinator.set_transport(None)
        first_coordinator.shutdown(0)
        connection.close()
        reopened_connection = sqlite3.connect(path, timeout=2)
        self.connections.append(reopened_connection)
        reopened = SyncTracker(reopened_connection)
        due = (datetime.now().astimezone() - timedelta(seconds=1)).isoformat(
            timespec="seconds"
        )
        reopened_connection.execute(
            "UPDATE sync_metadata SET next_retry_at=? WHERE id=1", (due,)
        )
        reopened_connection.commit()

        retry_root = FakeRoot()
        retry_coordinator = SyncCoordinator(
            retry_root,
            reopened,
            path,
            "hotel",
            transport=transport_with_lost_response,
            quiet_seconds=0,
            retry_base_seconds=1,
        )
        self.addCleanup(self.stop_coordinator, retry_coordinator)
        retry_root.run(retry_root.latest_active())
        retry_coordinator._thread.join(2)
        retry_coordinator._poll_worker()

        self.assertEqual(attempts, [resolution_id, resolution_id])
        self.assertEqual(server_application_count, 1)
        self.assertEqual(
            reopened_connection.execute(
                "SELECT COUNT(*) FROM sync_operations WHERE action='RESOLVE'"
            ).fetchone()[0],
            1,
        )
        self.assertEqual(reopened.conflicts(include_resolved=True)[0]["status"], "resolved")
        self.assertEqual(
            reopened_connection.execute(
                "SELECT COUNT(*) FROM saidas WHERE id=?", (sale_id,)
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            reopened_connection.execute(
                "SELECT COUNT(*) FROM itens_saida WHERE id=?", (item_id,)
            ).fetchone()[0],
            1,
        )

    def test_coordinator_persists_business_conflict_separately_from_confirmations(self):
        path, connection, tracker = self.database()
        conflicted_id = self.add_product(connection, tracker, "arroz")
        confirmed_id = self.add_product(connection, tracker, "feijao")
        root = FakeRoot()
        coordinator = SyncCoordinator(
            root,
            tracker,
            path,
            "hotel",
            transport=lambda *_: SyncBatchResponse(
                confirmed_operation_ids=(confirmed_id,),
                conflicts=(
                    SyncConflict(
                        conflicted_id,
                        "conflict-1",
                        {
                            "kind": "insufficient_stock",
                            "product_name": "Arroz",
                            "requested_quantity": 4,
                            "available_quantity": 2,
                        },
                        "2026-10-28T12:00:00-03:00",
                    ),
                ),
            ),
            quiet_seconds=0,
        )
        self.addCleanup(self.stop_coordinator, coordinator)

        root.run(root.latest_active())
        coordinator._thread.join(2)
        coordinator._poll_worker()

        statuses = dict(connection.execute(
            "SELECT operation_id, status FROM sync_operations"
        ).fetchall())
        self.assertEqual(statuses[conflicted_id], "pending")
        self.assertEqual(statuses[confirmed_id], "synced")
        self.assertEqual(tracker.status().conflict_count, 1)
        self.assertEqual(tracker.status().pending_count, 0)

    def test_permanent_rejection_does_not_retry_automatically(self):
        path, connection, tracker = self.database()
        self.add_product(connection, tracker, "arroz")
        root = FakeRoot()
        coordinator = SyncCoordinator(
            root, tracker, path, "hotel",
            transport=lambda *_: (_ for _ in ()).throw(PermanentSyncError("private response")),
            quiet_seconds=0,
        )
        self.addCleanup(self.stop_coordinator, coordinator)
        root.run(root.latest_active())
        coordinator._thread.join(2)
        coordinator._poll_worker()

        self.assertEqual(tracker.status().state, "failed")
        self.assertIsNone(tracker.status().next_retry_at)
        self.assertEqual(tracker.status().pending_count, 1)
        self.assertNotIn("private response", tracker.status().last_error)

    def test_distinct_database_files_keep_distinct_tenant_queues(self):
        _hotel_path, hotel_db, hotel_tracker = self.database("hotel.db")
        _restaurant_path, restaurant_db, restaurant_tracker = self.database("restaurant.db")
        hotel_id = self.add_product(hotel_db, hotel_tracker, "arroz")
        self.assertEqual(hotel_tracker.pending_operations()[0].operation_id, hotel_id)
        self.assertEqual(restaurant_tracker.status().pending_count, 0)
        self.assertEqual(restaurant_tracker.pending_operations(), [])

    def test_reopening_recovers_interrupted_attempt_without_dropping_queue(self):
        _path, connection, tracker = self.database()
        operation_id = self.add_product(connection, tracker, "arroz")
        connection.execute("UPDATE sync_metadata SET state='syncing' WHERE id=1")
        connection.commit()

        reopened = SyncTracker(connection)
        self.assertEqual(reopened.status().state, "pending")
        self.assertEqual(reopened.pending_operations()[0].operation_id, operation_id)

    def test_existing_queue_schema_is_extended_without_replacing_it(self):
        path = Path(self.temp_dir.name) / "legacy.db"
        connection = sqlite3.connect(path)
        self.connections.append(connection)
        connection.executescript(
            """
            CREATE TABLE sync_operations (
                operation_id TEXT PRIMARY KEY, entity TEXT NOT NULL,
                action TEXT NOT NULL, payload TEXT NOT NULL,
                created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending'
            );
            CREATE TABLE sync_metadata (
                id INTEGER PRIMARY KEY, state TEXT NOT NULL,
                last_sync_at TEXT, last_error TEXT
            );
            INSERT INTO sync_metadata VALUES (1, 'syncing', NULL, NULL);
            INSERT INTO sync_operations VALUES
                ('stable-id', 'produtos', 'INSERT', '{}', '2026-01-01T00:00:00+00:00', 'pending');
            """
        )
        connection.commit()

        tracker = SyncTracker(connection)
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(sync_metadata)")
        }
        self.assertIn("retry_count", columns)
        self.assertIn("next_retry_at", columns)
        self.assertEqual(tracker.status().state, "pending")
        self.assertEqual(tracker.pending_operations()[0].operation_id, "stable-id")

    def test_closing_attempt_is_bounded_and_preserves_pending_work(self):
        path, connection, tracker = self.database()
        operation_id = self.add_product(connection, tracker, "arroz")
        root = FakeRoot()

        def transport(*_args):
            time.sleep(0.1)
            raise TimeoutError()

        coordinator = SyncCoordinator(root, tracker, path, "hotel", transport=transport)
        started = time.monotonic()
        closed = coordinator.shutdown(timeout=0.01)
        elapsed = time.monotonic() - started

        self.assertFalse(closed)
        self.assertLess(elapsed, 0.08)
        coordinator._thread.join(2)
        self.assertEqual(tracker.status().pending_count, 1)
        self.assertEqual(tracker.pending_operations()[0].operation_id, operation_id)


if __name__ == "__main__":
    unittest.main()
