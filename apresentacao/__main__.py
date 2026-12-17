"""Início local por padrão. Demonstração e verificação nunca usam a raiz real."""
import argparse
from contextlib import contextmanager
from itertools import combinations
from secrets import token_hex
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from dados.paths import data_root
from dados.recursos import bancos_aplicacao
from dados.sync import get_sync_coordinator, shutdown_coordinators
from dados.usuarios import database, servico
from .acesso import Acesso
from .operacoes import BasesLocais, sinteticas
from .tarefas import AgendaQt
from .tema import aplicar


@contextmanager
def local():
    raiz = data_root().resolve()
    bases = BasesLocais((k, raiz / k / "estoque.db") for k in ("hotel", "restaurante"))
    bases.raiz = raiz
    bases.usuarios = raiz / "usuarios/usuarios.db"
    caminhos = [*bases.values(), bases.usuarios]
    for caminho in caminhos:
        if caminho.resolve() != caminho or (caminho.exists() and not caminho.is_file()):
            raise ValueError("Caminho de banco inválido.")
    for a, b in combinations(caminhos, 2):
        if a.exists() and b.exists() and a.samefile(b):
            raise ValueError("Os bancos precisam ser independentes.")
    with bancos_aplicacao() as bancos:
        if database.DB != bases.usuarios or any(b.DB != bases[b.chave] for b in bancos):
            raise RuntimeError("A raiz de dados mudou.")
        agenda = AgendaQt()
        try:
            for banco in bancos:
                get_sync_coordinator(agenda, banco.sync_tracker, banco.DB, banco.chave)
            bases.ativa = True
            yield bases, bases.usuarios
        finally:
            bases.ativa = False
            shutdown_coordinators()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Proj-Estoque")
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--demo", action="store_true", help="Dados temporários")
    grupo.add_argument("--verificar", action="store_true", help="Teste automático isolado")
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    aplicar(app)
    senha = token_hex(6) if args.demo or args.verificar else None
    from .relatorios import CNPJ
    CNPJ.demonstracao = bool(senha)
    ambiente = sinteticas(senha=senha) if senha else local()
    try:
        with ambiente as bases:
            w = Acesso(*bases, primeiro=not senha and not servico.existem_usuarios())
            w.show()
            try:
                if args.demo:
                    QMessageBox.information(w, "Demonstração",
                        f"Usuário: laboratorio\nSenha temporária: {senha}\nOs dados serão descartados ao fechar.")
                if args.verificar:
                    w.usuario.setText("laboratorio")
                    w.senha.setText(senha)
                    w.entrar()
                    timer = QTimer(w)
                    def verificar():
                        if w.sessao.esta_logado() and not w.janela:
                            w.abrir("hotel")
                            w.janela.abrir()
                        elif w.janela and w.janela.relatorio.completo:
                            timer.stop()
                            app.exit(0)
                    timer.timeout.connect(verificar)
                    timer.start(50)
                    limite = QTimer(w, singleShot=True)
                    limite.timeout.connect(lambda: app.exit(2))
                    limite.start(15000)
                return app.exec()
            finally:
                w.close()
    except Exception as erro:
        if not args.verificar:
            QMessageBox.critical(None, "Falha ao iniciar o estoque", str(erro))
        return 1
    finally:
        CNPJ.demonstracao = False


if __name__ == "__main__":
    sys.exit(main())
