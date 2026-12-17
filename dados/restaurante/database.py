"""Abertura explícita em dados.recursos."""
from dados.banco_estoque import BancoEstoque

banco = BancoEstoque("restaurante", "Restaurante")
q = banco.q
run = banco.run
execute = banco.execute
commit = banco.commit
rollback = banco.rollback
