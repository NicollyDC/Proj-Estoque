"""Composição dos bancos locais. O processo de interface possui uma única sessão."""
from contextlib import ExitStack, contextmanager

from dados.hotel.database import banco as hotel
from dados.restaurante.database import banco as restaurante
from dados.usuarios import database as usuarios
from dados.paths import data_root
from sessao import sessao


@contextmanager
def bancos_aplicacao():
    raiz = data_root().resolve()
    with ExitStack() as recursos:
        usuarios.inicializar(raiz)
        recursos.callback(usuarios.fechar)
        for banco in (hotel, restaurante):
            banco.abrir(raiz, sessao)
            recursos.callback(banco.fechar)
        yield hotel, restaurante
