"""Negative regression checks for the owner acceptance verifier, never live evidence."""
import socket
import unittest
from copy import deepcopy
from unittest.mock import patch

from scripts.web5_owner_acceptance import (
    AcceptanceError, check_journal, verify_additive, probe_port, check_recorded_http,
)


class OwnerAcceptanceTests(unittest.TestCase):
    def test_port_probe_allows_closed_connections_but_rejects_active_listener(self):
        with socket.socket() as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("127.0.0.1", 0))
            port = server.getsockname()[1]
            server.listen()
            with self.assertRaises(AcceptanceError):
                probe_port(port)
            with socket.create_connection(("127.0.0.1", port), timeout=2) as client:
                accepted, _ = server.accept()
                accepted.close()  # server initiates close; retain TIME_WAIT
                self.assertEqual(client.recv(1), b"")
        probe_port(port)

    def test_recorded_http_requires_snapshot_and_no_live_authority(self):
        record = {"id": "web5-acceptance", "revision": 2, "run_id": "r"}
        detail = {"result": None, "save_available": False}
        recorded = {"run": {"run_id": "r"}, "provenance": "recorded"}
        with patch("scripts.web5_owner_acceptance.api", side_effect=[record, detail, recorded]):
            check_recorded_http(1234, record)
        for responses in ([{**record, "revision": 1}, detail, recorded],
                          [record, {**detail, "save_available": True}, recorded],
                          [record, {**detail, "result": {}}, recorded],
                          [record, detail, {**recorded, "provenance": "live"}]):
            with patch("scripts.web5_owner_acceptance.api", side_effect=responses):
                with self.assertRaises(AcceptanceError):
                    check_recorded_http(1234, record)

    def test_journal_rejects_missing_or_mixed_terminal_evidence(self):
        journal = {"run": {"run_id": "r", "project_id": "p", "state": "completed",
                           "outcome": "complete", "capture_mode": "detailed", "journal_status": "complete"},
                   "events": [{"seq": 1, "run_id": "r", "kind": "run_end"}]}
        check_journal(journal, "r", "p")
        for changed in ({"seq": 2}, {"run_id": "other"}, {"kind": "feedback"}):
            bad = deepcopy(journal)
            bad["events"][0].update(changed)
            with self.assertRaises(AcceptanceError):
                check_journal(bad, "r", "p")

    def test_additive_snapshot_requires_exact_old_revision_and_new_coverage(self):
        first = {"id": "p", "revision": 1, "requirements": [{"id": "R1", "description": "First"}],
                 "architecture": {"pattern": "monolith", "stack": ["Python"]},
                 "decisions": ["Local only"], "tasks": [{"requirement_ids": ["R1"]}]}
        second = deepcopy(first)
        second["revision"] = 2
        second["requirements"].append({"id": "R2", "description": "Search"})
        second["tasks"].append({"requirement_ids": ["R2"]})
        verify_additive(first, deepcopy(first), second)
        bad = deepcopy(second)
        bad["tasks"].pop()
        with self.assertRaises(AcceptanceError):
            verify_additive(first, first, bad)
        historical = deepcopy(first)
        historical["decisions"].append("Changed")
        with self.assertRaises(AcceptanceError):
            verify_additive(first, historical, second)
