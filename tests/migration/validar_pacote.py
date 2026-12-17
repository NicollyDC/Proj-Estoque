"""Prepara e testa uma instalação portátil sintética, sem substituir instalações."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import tempfile
import json
import zipfile

pasta = Path(__file__).resolve().parents[2] / ".venv/build-oficial"
origem = pasta / "dist/ProjEstoque"
destino = pasta.parents[1] / "dist/ProjEstoque-Qt"
extensoes = {".exe", ".pyd", ".dll", ".zip", ".pem", ".qm"}
ignorar = {"qtvirtualkeyboardplugin.dll", "qpdf.dll", "qt6pdf.dll", "qt6virtualkeyboard.dll",
           "qt6quick.dll", "qt6opengl.dll", "qdirect2d.dll"}

def manifesto(p):
    return {str(f.relative_to(p)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in p.rglob("*") if f.is_file()}

def testar(p, dados, nome="ProjEstoque.exe"):
    env = {**os.environ, "PROJ_ESTOQUE_DATA_DIR": str(dados), "LOCALAPPDATA": str(dados)}
    casos = [(["--verificar"], 0)]
    for args, esperado in casos:
        proc = subprocess.run([str(p/nome), *args], cwd=p, env=env, timeout=45)
        if proc.returncode != esperado or dados.exists():
            raise RuntimeError((args, proc.returncode, dados.exists()))

def preparar():
    if not (origem/"ProjEstoque.exe").is_file():
        raise RuntimeError("Compile o laboratório primeiro.")
    destino.mkdir(parents=True, exist_ok=True)
    esperados = {}
    for f in origem.rglob("*"):
        nome = f.name.lower()
        if not f.is_file() or nome in ignorar or nome.startswith("qt6qml") or nome in {"py.typed", "lorem ipsum.txt"}:
            continue
        if f.suffix.lower() not in extensoes or (f.suffix == ".exe" and nome != "projestoque.exe"):
            raise ValueError(f.name)
        if f.suffix == ".pem" and (nome != "cacert.pem" or b"PRIVATE KEY" in f.read_bytes()):
            raise ValueError(f.name)
        if f.suffix == ".zip":
            with zipfile.ZipFile(f) as z:
                if any(not n.endswith(".pyc") for n in z.namelist()):
                    raise ValueError(f.name)
        alvo = destino / f.relative_to(origem)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        esperados[str(f.relative_to(origem))] = hashlib.sha256(f.read_bytes()).hexdigest()
        if not alvo.exists():
            with alvo.open("xb") as saida, f.open("rb") as entrada:
                shutil.copyfileobj(entrada, saida)
    hashes = manifesto(destino)
    if hashes != esperados:
        raise RuntimeError("A pasta de saída contém arquivos diferentes. Use um diretório limpo.")
    validar_atualizacao(hashes)
    (pasta/"manifesto.json").write_text(json.dumps(hashes, indent=2),encoding="utf8")


def verificar_modulos():
    from PyInstaller.archive.readers import CArchiveReader
    import marshal
    arquivo = CArchiveReader(str(destino / "ProjEstoque.exe"))
    modulos = arquivo.open_embedded_archive("PYZ.pyz")
    proibidos = {"estoque_hotel", "estoque_restaurante", "tkinter", "_tkinter", "ui", "qt_lab", "tests", "PIL", "login"}
    if "apresentacao.__main__" not in modulos.toc:
        raise RuntimeError("Entrada Qt ausente")
    for nome in modulos.toc:
        if nome.split(".")[0] in proibidos or nome.startswith("dados.supabase"):
            raise ValueError(nome)
        if nome.startswith(("apresentacao.", "dados.", "relatorios.")):
            codigo = marshal.dumps(modulos.extract(nome))
            if any(p in codigo for p in (b"somente-teste", b"PRIVATE KEY-----", b"apenas-local")):
                raise RuntimeError("Material de teste ou chave em " + nome)


def validar_atualizacao(hashes):
    verificar_modulos()
    antiga = pasta.parent / "fase6/Homologacao"
    if not antiga.is_dir():
        antiga = destino
    executavel = "EstoqueLab.exe" if antiga != destino else "ProjEstoque.exe"
    if any(f.is_file() and (f.suffix.lower() not in extensoes or f.name.startswith(".")) and
           f.name not in ("py.typed", "Lorem ipsum.txt") for f in antiga.rglob("*")):
        raise RuntimeError("Revisar conteúdo da instalação anterior")
    anterior_hash = manifesto(antiga)
    with tempfile.TemporaryDirectory() as tmp:
        raiz = Path(tmp)
        dados = raiz / "proibido"
        anterior = shutil.copytree(antiga, raiz/"anterior")
        testar(anterior, dados, executavel)
        nova = shutil.copytree(destino, raiz/"nova")
        if manifesto(nova) != hashes:
            raise RuntimeError("Cópia inconsistente")
        testar(nova, dados)
        (nova/"ProjEstoque.exe").write_bytes(b"falha simulada")
        if manifesto(nova) == hashes:
            raise RuntimeError("Falha de integridade não detectada")
        testar(anterior, dados, executavel)
        if manifesto(anterior) != anterior_hash:
            raise RuntimeError("Rollback inconsistente")
    print("Instalação, segunda cópia, detecção de dano e retorno verificados",len(hashes))

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--retestar"]:
        hashes = json.loads((pasta/"manifesto.json").read_text("utf8"))
        if manifesto(destino) != hashes:
            raise RuntimeError("Pacote divergente")
        validar_atualizacao(hashes)
    else:
        preparar()
