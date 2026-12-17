"""Executar com python -I -B tests/migration/run.py [qt]."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    repo = Path(__file__).resolve().parents[2]
    modos = ("qt", "gerencial", "movimentos", "perfil5", "ciclos5", "inicio5", "estabilidade6", "capturas")
    if sys.argv[1:] and (len(sys.argv) != 2 or sys.argv[1] not in modos):
        raise SystemExit(", ".join(modos))
    with tempfile.TemporaryDirectory(prefix="proj_estoque_lab_") as temp:
        base = Path(temp).resolve()
        for folder in ["", "tests", "tests/migration", "dados", "relatorios", "apresentacao"]:
            for file in (repo / folder).glob("**/*.py" if folder not in ("", "tests") else "*.py"):
                target = base / file.relative_to(repo)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
        (base / "supabase/migrations").mkdir(parents=True)
        for source in [repo / "supabase/config.toml", *(repo / "supabase/migrations").glob("*.sql")]:
            shutil.copyfile(source, base / source.relative_to(repo))
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
            ("PROJ_ESTOQUE", "SUPABASE", "R2_", "CLOUDFLARE", "AWS_"))}
        env.update(PROJ_ESTOQUE_CNPJ_HOTEL="1"*14, PROJ_ESTOQUE_CNPJ_RESTAURANTE="2"*14,
                   TEMP=temp, TMP=temp, LOCALAPPDATA=temp, PROJ_ESTOQUE_DATA_DIR=str(base / "lab"))
        def run(*args):
            subprocess.run([sys.executable, "-I", "-B", "tests/migration/child.py", *args],
                           cwd=base, env=env, check=True, timeout=300)
        if sys.argv[1:] == ["estabilidade6"]:
            import time
            for n, ciclos in [(100, 400), (10000, 120)]:
                run("ciclos5", str(time.perf_counter()), str(n), str(ciclos))
        elif sys.argv[1:] == ["capturas"]:
            destino = repo / "docs/migration/capturas7"
            destino.mkdir(exist_ok=True)
            for modo in ("escrita", "migrada"):
                run(modo)
                for png in base.glob(modo + "-*.png"):
                    shutil.copyfile(png, destino / png.name)
        elif sys.argv[1:] == ["perfil5"]:
            run("perfil5")
        elif sys.argv[1:] in (["inicio5"], ["ciclos5"]):
            import time
            casos = [(1000,0)]*20 if sys.argv[1]=="inicio5" else [(100,200),(10000,20)]
            for n, ciclos in casos:
                run("ciclos5",str(time.perf_counter()),str(n),str(ciclos))
        elif sys.argv[1:] == ["qt"]:
            for escala in ("1", "1.5", "2"):
                env["QT_SCALE_FACTOR"] = escala
                run("teste_qt")
        elif sys.argv[1:] == ["gerencial"]:
            for n in (100, 1000, 10000):
                run("gerencial", str(n))
        elif sys.argv[1:] == ["movimentos"]:
            run("movimentos")
        else:
            for group in ("legacy", "reports", "defects", "flows", "lifecycle", "equivalencia", "sem_tk", "arquitetura"):
                run(group)


if __name__ == "__main__":
    main()
