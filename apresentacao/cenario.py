"""Apenas bases novas em diretório temporário privado."""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from dados.esquema_estoque import preparar_esquema
from dados.sqlite_local import conectar


@contextmanager
def laboratorio(n=1000):
    with TemporaryDirectory(prefix="estoque_qt_") as pasta:
        arquivos = {}
        for chave, nome in (("hotel", "Hotel"), ("restaurante", "Restaurante")):
            arquivo = Path(pasta, chave + ".db")
            arquivos[chave] = arquivo
            with closing(conectar(arquivo)) as db:
                preparar_esquema(db)
                db.create_function("proj_estoque_auditoria_ativa", 0, lambda: 1)
                ids = range(1, n + 1)
                with db:
                    db.executemany("""INSERT INTO produtos
                        (id,codigo,nome,unidade,minimo,destinacao,preco_venda)
                        VALUES(?,?,?,'UN',?,?,?)""",
                        ((i, f"P{i:05}", f"{nome} · {('Café','Água','Toalha','Arroz')[i%4]} {i:05}",
                          90 if i%5 == 0 else 5, "Revenda" if i%2 else "Uso e Consumo",
                          8 if i%2 else None) for i in ids))
                    for dia in range(1, 11):
                        data = f"2026-01-{dia:02}"
                        db.execute("INSERT INTO notas(id,numero,fornecedor,data) VALUES(?,?,?,?)",
                                   (dia, str(dia), f"Fornecedor {dia}", data))
                        db.execute("INSERT INTO saidas(id,tipo,data_hora) VALUES(?,'venda',?)", (dia,data))
                        db.executemany("""INSERT INTO itens(nota_id,produto_id,qtd,qtd_estoque,valor_total,valor_unit,descricao)
                                       VALUES(?,?,10,10,?,?,?)""",
                                       ((dia,i,10*(2+i%4),2+i%4,f"{nome} · Item {i:05}") for i in ids))
                        db.executemany("""INSERT INTO itens_saida(saida_id,produto_id,qtd,valor_unit,subtotal)
                                       VALUES(?,?,2,?,?)""", ((dia,i,2+i%4,2*(2+i%4)) for i in ids))
        yield arquivos


def leitura(caminho):
    con = sqlite3.connect(caminho.as_uri()+"?mode=ro", uri=True, timeout=1)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only=ON")
    con.execute("BEGIN")
    return con
