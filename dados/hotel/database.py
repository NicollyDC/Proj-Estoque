"""Abertura explícita em dados.recursos."""
from dados.banco_estoque import BancoEstoque

banco = BancoEstoque("hotel", "Hotel Lorde Camburi")
q = banco.q
run = banco.run
execute = banco.execute
commit = banco.commit
rollback = banco.rollback
