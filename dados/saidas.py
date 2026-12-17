"""Saídas em unidade-base. Uma conexão por estabelecimento e thread."""
from datetime import datetime
import math

from dados.estoque import ESTOQUE_SQL

TIPOS = ["perda", "uso e consumo", "venda"]


class CustoAlterado(ValueError):
    """A confirmação anterior perdeu a validade."""


class SaldoInsuficiente(ValueError):
    """Saldo disponível no instante da tentativa."""


def listar(db):
    return db.q("""
        SELECT s.*, COUNT(i.id) AS itens, COALESCE(SUM(i.subtotal), 0) AS total
        FROM saidas s LEFT JOIN itens_saida i ON i.saida_id = s.id
        GROUP BY s.id ORDER BY s.data_hora DESC, s.id DESC
    """)


def salvar(db, responsavel, tipo, sid=None):
    responsavel = responsavel.strip()
    if not responsavel:
        raise ValueError("Informe quem retirou os produtos.")
    if tipo not in TIPOS:
        raise ValueError("Selecione o tipo da saída.")
    if sid is None:
        return db.run("""INSERT INTO saidas(responsavel, tipo, data_hora)
                         VALUES (?, ?, ?)""",
                      (responsavel, tipo, datetime.now().strftime("%Y-%m-%d %H:%M"))).lastrowid
    if not db.run("UPDATE saidas SET responsavel=?, tipo=? WHERE id=?",
                  (responsavel, tipo, sid)).rowcount:
        raise ValueError("Esta saída não foi encontrada.")
    return sid


def cabecalho(db, sid):
    return db.q("SELECT * FROM saidas WHERE id=?", (sid,))


def detalhes(db, sid):
    itens = db.q("""SELECT i.*, p.codigo, p.nome, p.unidade
                    FROM itens_saida i JOIN produtos p ON p.id=i.produto_id
                    WHERE saida_id=? ORDER BY i.id""", (sid,))
    return itens, sum(i["subtotal"] or 0 for i in itens)


def produtos(db, termo):
    rows = db.q(ESTOQUE_SQL + " WHERE ativo=1 ORDER BY p.nome")
    return [p for p in rows if termo.lower() in f"{p['codigo']} {p['nome']}".lower()]


def custo_saldo(db, pid):
    dados = db.q(ESTOQUE_SQL + " WHERE p.id=?", (pid,))
    if not dados:
        return None, 0
    quantidade = float(dados[0]["estoque"] or 0)
    if quantidade <= 0:
        return None, max(quantidade, 0)
    return float(dados[0]["valor_unitario"] or 0), quantidade


def quantidade_base(texto):
    try:
        qtd = float(str(texto).replace(",", "."))
        if math.isfinite(qtd) and qtd > 0:
            return qtd
    except ValueError:
        pass
    raise ValueError("Informe uma quantidade maior que zero.")


def adicionar(db, sid, pid, quantidade, custo_confirmado):
    qtd = quantidade_base(quantidade)
    with db.transacao():
        custo, saldo = custo_saldo(db, pid)
        if qtd > saldo:
            raise SaldoInsuficiente(saldo)
        if not math.isfinite(custo * qtd):
            raise ValueError("Custo inválido para esta quantidade.")
        if custo != custo_confirmado:
            raise CustoAlterado(custo)
        return db.execute("""INSERT INTO itens_saida(
                saida_id, produto_id, qtd, valor_unit, subtotal)
                VALUES (?, ?, ?, ?, ?)""",
                (sid, pid, qtd, custo, round(qtd * custo, 2))).lastrowid


def excluir_item(db, sid, iid):
    with db.transacao():
        if not db.q("SELECT id FROM itens_saida WHERE id=? AND saida_id=?", (iid, sid)):
            raise ValueError("Item não encontrado nesta saída.")
        db.execute("DELETE FROM itens_saida WHERE id=?", (iid,))


def vazia(db, sid):
    return not db.q("SELECT 1 FROM itens_saida WHERE saida_id=? LIMIT 1", (sid,))


def excluir(db, sid, *, apenas_vazia=False):
    with db.transacao():
        if apenas_vazia and not vazia(db, sid):
            raise ValueError("A saída recebeu itens e não pode ser apagada como vazia.")
        db.execute("DELETE FROM saidas WHERE id=?", (sid,))
