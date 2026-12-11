"""Readiness probe uses only the configured local HTTP endpoint."""
import unittest
from unittest.mock import patch

from planforge.api.healthcheck import main


class HealthcheckTests(unittest.TestCase):
    @patch.dict("os.environ", {"PLANFORGE_UI_PORT": "18501"}, clear=True)
    @patch("planforge.api.healthcheck.HTTPConnection")
    def test_exact_ready_response(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"ready":true}'
        self.assertEqual(main(), 0)
        connection.assert_called_once_with("127.0.0.1", 18501, timeout=3)
        connection.return_value.request.assert_called_once_with("GET", "/health")
        response.read.assert_called_once_with(1024)
        connection.return_value.close.assert_called_once()

    @patch.dict("os.environ", {}, clear=True)
    @patch("planforge.api.healthcheck.HTTPConnection")
    def test_unavailable_or_invalid_is_not_ready(self, connection):
        response = connection.return_value.getresponse.return_value
        for status, body in ((503, b'{"ready":true}'), (200, b'{"ready":false}'),
                             (200, b'invalid'), (200, b'{"ready":true,"extra":1}')):
            with self.subTest(status=status, body=body):
                response.status = status
                response.read.return_value = body
                self.assertEqual(main(), 1)
        connection.side_effect = OSError("unavailable")
        self.assertEqual(main(), 1)

    @patch.dict("os.environ", {"PLANFORGE_UI_PORT": "invalid"}, clear=True)
    @patch("planforge.api.healthcheck.HTTPConnection")
    def test_invalid_settings_fail_closed(self, connection):
        self.assertEqual(main(), 1)
        connection.assert_not_called()
