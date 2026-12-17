"""Medições Windows na cópia temporária. Sem acesso aos bancos originais."""
import ctypes
import os
import statistics
import sys
import time
from collections import defaultdict


def memory():
    # PROCESS_MEMORY_COUNTERS, WorkingSetSize no segundo SIZE_T.
    class Counters(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("faults", ctypes.c_uint32),
                    ("values", ctypes.c_size_t * 9)]
    data = Counters()
    data.size = ctypes.sizeof(data)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(data), data.size):
        raise ctypes.WinError()
    return data.values[1] / 1048576


def describe(label, values):
    from math import ceil
    print(label, len(values), round(statistics.median(values), 3),
          round(sorted(values)[ceil(.95 * len(values)) - 1], 3), flush=True)


def populate(db, n, label):
    c = db.con
    ids = range(1, n + 1)
    with c, db.servico_produtos._contexto_auditoria():
        c.executemany("""INSERT INTO produtos(id,codigo,nome,unidade,destinacao)
          VALUES (?,?,?,'UN','Uso e Consumo')""",
                      ((i, str(i), f"{label} {n-i:05}") for i in ids))
        for day in range(1, 11):
            date = f"2026-01-{day:02}"
            c.execute("INSERT INTO notas(id,numero,fornecedor,data) VALUES(?,?,?,?)",
                      (day, str(day), f"F{day}", date))
            c.execute("INSERT INTO saidas(id,tipo,data_hora) VALUES(?,'venda',?)", (day, date))
            c.executemany("""INSERT INTO itens(nota_id,produto_id,qtd,qtd_estoque,valor_total,valor_unit)
                VALUES(?,?,10,10,20,2)""", ((day, i) for i in ids))
            c.executemany("""INSERT INTO itens_saida(saida_id,produto_id,qtd,valor_unit,subtotal)
                VALUES(?,?,2,2,4)""", ((day, i) for i in ids))


def medir_movimentos(lab):
    from unittest.mock import Mock
    from dados.banco_estoque import BancoEstoque
    from dados import entradas, saidas
    from dados.servicos_produtos import estoque_inicial
    from dados.xml_import import ler_xml_nfe_bytes

    db = BancoEstoque("hotel", "Hotel")
    db.abrir(lab, Mock(usuario_id=1, usuario="lab", nome="Lab"))
    try:
        populate(db, 10000, "P")
        svc = db.servico_produtos
        tempos = defaultdict(list)

        def medir(nome, funcao, *args):
            inicio = time.perf_counter()
            resultado = funcao(*args)
            tempos[nome].append((time.perf_counter() - inicio) * 1000)
            return resultado

        detalhe = "<det><prod><cProd>X</cProd><qCom>2</qCom><vProd>6</vProd></prod></det>"
        for i in range(20):
            dados = dict(codigo=f"P{i}", nome="Novo", unidade="UN", minimo=0, ativo=1,
                         destinacao="Revenda", preco_venda=5, finalidade="venda")
            pid = medir("cadastro", svc.cadastrar, dados, estoque_inicial("2", "5", "10"))
            medir("ajuste", svc.ajustar, pid, 10, 9, "Inventário", "", "")
            xml = (f'<NFe><infNFe Id="NFe{i:044}"><ide><nNF>{i}</nNF></ide>'
                   '<dest><CNPJ>00000000000000</CNPJ></dest>' + detalhe * 20 + '</infNFe></NFe>')
            nota, itens = medir("xml", ler_xml_nfe_bytes, xml.encode())
            nid, total, _ = medir("importacao", entradas.importar, db, nota, itens, "00000000000000")
            assert total == 20
            iid = entradas.itens(db, nid)[0]["id"]
            item = dict(cod_forn=str(i), descricao="Item", qtd="2", unidade="UN",
                        fator="1", qtd_estoque="", valor_total="4")
            medir("edicao", entradas.salvar_item, db, nid, iid, item, pid)
            medir("saida", saidas.adicionar, db, 1, i+1, 1, 2)
            assert svc.posicao(i+1)["estoque"] == 79
        for nome, serie in tempos.items():
            describe(nome, serie)
    finally:
        db.fechar()
