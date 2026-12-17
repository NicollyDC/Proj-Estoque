"""Entrada interna. Exige a cópia descartável criada por run.py."""
import os
import faulthandler
faulthandler.enable()
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit
from urllib.request import url2pathname

start = time.perf_counter()
base = Path.cwd().resolve()
lab = base / "lab"
if (not base.name.startswith("proj_estoque_lab_") or Path(__file__).resolve().parents[2] != base
        or os.environ.get("PROJ_ESTOQUE_DATA_DIR") != str(lab) or (base / ".git").exists()):
    raise SystemExit("Inicie por tests/migration/run.py")


def guard(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto", "subprocess.Popen",
                 "os.system", "os.startfile", "webbrowser.open"}:
        raise PermissionError("Laboratório offline")
    if event == "sqlite3.connect":
        path = os.fsdecode(args[0])
        if path == ":memory:":
            return
        if path.lower().startswith("file:"):
            uri = urlsplit(path)
            if uri.netloc or uri.query != "mode=ro":
                raise PermissionError("URI externa ou modo não autorizado")
            path = url2pathname(uri.path)
        if not Path(path).resolve().is_relative_to(base):
            raise PermissionError("SQLite externo ao laboratório")
    if event == "open" and isinstance(args[0], (str, bytes)):
        path = Path(os.fsdecode(args[0]))
        if (path.name == ".env" and (path.resolve() == base / ".env" or not path.resolve().is_relative_to(base))) or (path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}
                                   and not path.resolve().is_relative_to(base)):
            raise PermissionError("Arquivo operacional bloqueado")


sys.addaudithook(guard)
sys.path[:0] = [str(base), str(base / "tests"), str(base / "tests/migration")]
mode = sys.argv[1]
if mode in ("perfil5","ciclos5"):
    import desempenho5
    if mode == "perfil5":
        desempenho5.analisar()
    else:
        desempenho5.executar(float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
elif mode in ("migrada", "escrita"):
    import capturas
    getattr(capturas, mode)(lab)
elif mode == "gerencial":
    import comparar
    comparar.executar(start, int(sys.argv[2]))
elif mode == "movimentos":
    import benchmark
    benchmark.medir_movimentos(lab)
else:
    import unittest
    if mode in ("legacy", "flows", "equivalencia"):
        from PySide6.QtWidgets import QApplication
        app = QApplication([])
    loader = unittest.defaultTestLoader
    if mode == "legacy":
        # test_paths verifica o padrão sem override. A cópia não contém bancos.
        os.environ.pop("PROJ_ESTOQUE_DATA_DIR")
        suite = loader.discover("tests")
    elif mode == "reports":
        import test_relatorio_gerencial as original
        suite = unittest.TestSuite()
        for tenant in ("hotel", "restaurante"):
            case = type("Gerencial_" + tenant, (original.RelatorioGerencialTests,), {
                "arquivo": True,
                "estabelecimento": "Hotel Lorde Camburi" if tenant == "hotel" else "Restaurante",
            })
            suite.addTests(loader.loadTestsFromTestCase(case))
    else:
        suite = loader.loadTestsFromName(mode)
    print(mode, flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    import gc
    gc.collect()
    if not result.wasSuccessful() or result.skipped or not result.testsRun:
        raise SystemExit(1)
