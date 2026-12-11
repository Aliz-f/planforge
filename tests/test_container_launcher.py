"""Launcher regressions: only an explicit operator container mode widens bind."""
import contextlib
import io
import unittest
from unittest.mock import patch, sentinel

from planforge.api.app import main
from planforge.api.frontend import BUILD_ROOT, FrontendBuildError
from planforge.config import Settings


class ContainerLauncherTests(unittest.TestCase):
    def assert_launch(self, args, host, frontend_root):
        settings = Settings.from_env({"PLANFORGE_UI_PORT": "18501"})
        with patch("sys.argv", ["planforge.api", *args]), \
                patch("planforge.api.app.load_settings", return_value=settings), \
                patch("planforge.api.app.create_app", return_value=sentinel.app) as create, \
                patch("uvicorn.run") as run:
            main()
        create.assert_called_once_with(settings, frontend_root=frontend_root)
        run.assert_called_once_with(sentinel.app, host=host, port=18501,
                                    workers=1, reload=False, proxy_headers=False,
                                    access_log=False,
                                    **({"timeout_graceful_shutdown": 15} if "--container" in args else {}))

    def test_native_api_remains_loopback(self):
        self.assert_launch([], "127.0.0.1", None)

    def test_native_compiled_ui_remains_loopback(self):
        self.assert_launch(["--serve-ui"], "127.0.0.1", BUILD_ROOT)

    def test_explicit_container_compiled_ui_binds_bridge(self):
        self.assert_launch(["--serve-ui", "--container"], "0.0.0.0", BUILD_ROOT)

    def test_container_requires_compiled_ui_and_no_arbitrary_bind(self):
        for args in (["--container"], ["--serve-ui", "--cont"],
                     ["--serve-ui", "--host", "0.0.0.0"]):
            with self.subTest(args=args), patch("sys.argv", ["planforge.api", *args]), \
                    patch("planforge.api.app.load_settings") as load, \
                    patch("planforge.api.app.create_app") as create, \
                    patch("uvicorn.run") as run, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    main()
                self.assertEqual(exc.exception.code, 2)
                load.assert_not_called()
                create.assert_not_called()
                run.assert_not_called()

    def test_invalid_compiled_ui_fails_before_listening(self):
        settings = Settings.from_env({})
        with patch("sys.argv", ["planforge.api", "--serve-ui", "--container"]), \
                patch("planforge.api.app.load_settings", return_value=settings), \
                patch("planforge.api.app.create_app",
                      side_effect=FrontendBuildError("Missing compiled UI")), \
                patch("uvicorn.run") as run, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                main()
            self.assertEqual(exc.exception.code, 2)
            run.assert_not_called()
