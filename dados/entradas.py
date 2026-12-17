"""Entradas e NF-e. A interface confirma os dados antes de iniciar a escrita."""
from datetime import date
import math

from dados.estoque import calcular_quantidade_estoque, calcular_valor_unitario_estoque
from dados.xml_import import ler_xml_nfe_bytes
from dados.consulta_nfe import validar_chave
from dados.utilitarios import num as numero
from dados.servicos_produtos import preco_formulario, dados_produto, finalidade


def consultar(chave, transporte):
    chave = validar_chave(chave)
    nota, itens = ler_xml_nfe_bytes(transporte(chave))
    if nota["chave"].strip() != chave:
        raise RuntimeError("A chave retornada pela consulta não corresponde à chave informada.")
    return nota, itens


def nota_vals(r):
    df = (
        (r["data_fat"].strip() or date.today().isoformat())
        if r["faturada"]
        else None
    )

    return (
        r["numero"].strip(),
        r["fornecedor"].strip(),
        r["data"].strip(),
        int(r["faturada"]),
        df,
    )


def normalizar_cnpj(cnpj):
    """
    Remove máscara e deixa somente números.
    """
    if not cnpj:
        return ""

    return "".join(
        c for c in str(cnpj)
        if c.isdigit()
    )



def validar_destinatario(nota, esperado, nome):
    """
    Confere se o CNPJ da NF-e pertence ao estabelecimento.
    """

    cnpj_xml = normalizar_cnpj(
        nota.get("destinatario_cnpj")
    )

    cnpj_local = normalizar_cnpj(
        esperado
    )

    if not cnpj_xml:
        raise RuntimeError(
            "A NF-e não possui CNPJ de destinatário."
        )

    if cnpj_xml != cnpj_local:

        destinatario = (
            nota.get("destinatario")
            or "não identificado"
        )

        raise RuntimeError(
            f"Esta NF-e não pertence ao {nome}.\n\n"
            f"Destinatário encontrado:\n"
            f"{destinatario}\n"
            f"CNPJ: {cnpj_xml}\n\n"
            f"CNPJ esperado:\n"
            f"{cnpj_local}"
        )


def existente(db, chave):
    return db.q("SELECT id, numero FROM notas WHERE chave=?", (chave,))


def importar(db, nota, itens, esperado):
    validar_destinatario(nota, esperado, db.nome)
    chave = (nota.get("chave") or "").strip()
    with db.transacao():
        anterior = existente(db, chave) if chave else []
        if anterior:
            raise RuntimeError(f"Esta nota fiscal já foi importada.\n\nNº da nota: {anterior[0]['numero']}\nChave: {chave}")
        cur = db.execute(
            """
            INSERT INTO notas(numero, fornecedor, data, chave)
            VALUES (?, ?, ?, ?)
            """,
            (
                nota["numero"],
                nota["fornecedor"],
                nota["data"],
                chave or None,
            )
        )
        nid = cur.lastrowid
        ok = 0

        for item in itens:
            cod = item["codigo"]
            desc = item["descricao"]
            qtd = item["qtd"]
            un = item["unidade"]
            val = item["valor"]

            vinc = db.q(
                """
                SELECT * FROM vinculos
                WHERE fornecedor=? AND cod_forn=?
                """,
                (nota["fornecedor"], cod)
            )

            if vinc:
                pid = vinc[0]["produto_id"]
                fator = vinc[0]["fator"] or 1
                ok += 1
            else:
                pid = None
                fator = 1

            qtd_estoque = calcular_quantidade_estoque(qtd, fator)
            valor_unit = calcular_valor_unitario_estoque(val, qtd_estoque)

            validar_medidas(qtd, fator, qtd_estoque, val, valor_unit)
            db.execute(
                """
                INSERT INTO itens(
                    nota_id, cod_forn, descricao, qtd, unidade,
                    produto_id, fator, qtd_estoque, valor_total, valor_unit
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (nid, cod, desc, qtd, un, pid, fator, qtd_estoque, val, valor_unit)
            )

        return nid, len(itens), ok


def listar(db, termo):
    return db.q("""
        SELECT n.*,
        (SELECT COUNT(*) FROM itens WHERE nota_id=n.id) AS qi,
        (SELECT SUM(valor_total) FROM itens WHERE nota_id=n.id) AS valor_itens,
        (SELECT COUNT(*) FROM itens WHERE nota_id=n.id AND produto_id IS NULL) AS sv
        FROM notas n WHERE numero LIKE ? ORDER BY data DESC, id DESC
    """, (f"%{termo.strip()}%",))


def salvar_nota(db, dados, nid=None):
    valores = nota_vals(dados)
    if nid is None:
        return db.run("""INSERT INTO notas(numero, fornecedor, data, faturada, data_faturamento)
                         VALUES (?, ?, ?, ?, ?)""", valores).lastrowid
    db.run("""UPDATE notas SET numero=?, fornecedor=?, data=?, faturada=?, data_faturamento=?
              WHERE id=?""", valores + (nid,))


def nota(db, nid):
    return db.q("SELECT * FROM notas WHERE id=?", (nid,))[0]


def itens(db, nid):
    return db.q("""SELECT i.*, p.codigo || ' - ' || p.nome AS prod
                   FROM itens i LEFT JOIN produtos p ON p.id=i.produto_id
                   WHERE nota_id=?""", (nid,))


def produtos(db):
    return {f"{r['codigo']} - {r['nome']}": r["id"]
            for r in db.q("SELECT * FROM produtos ORDER BY nome")}


def item(db, nid, iid):
    rows = db.q("""SELECT i.*, n.fornecedor forn, n.data emissao FROM itens i
                   JOIN notas n ON n.id=i.nota_id WHERE i.id=? AND i.nota_id=?""", (iid, nid))
    if not rows:
        raise ValueError("Item não encontrado nesta nota.")
    return rows[0]


def conferir_saldo(db, pid):
    if pid and db.servico_produtos.posicao(pid)["estoque"] < 0:
        raise ValueError("Esta operação deixaria o estoque negativo.")


def excluir_nota(db, nid):
    with db.transacao():
        produtos = db.q("SELECT DISTINCT produto_id FROM itens WHERE nota_id=?", (nid,))
        db.execute("DELETE FROM notas WHERE id=?", (nid,))
        for row in produtos:
            conferir_saldo(db, row[0])


def excluir_item(db, nid, iid):
    with db.transacao():
        anterior = item(db, nid, iid)
        db.execute("DELETE FROM itens WHERE id=?", (iid,))
        conferir_saldo(db, anterior["produto_id"])


def validar_medidas(qtd, fator, estoque, total, custo):
    if (not all(math.isfinite(x) for x in (qtd, fator, estoque, total or 0, custo))
            or fator <= 0 or qtd < 0 or estoque < 0):
        raise ValueError("Confira a quantidade, o fator e os valores do item.")


def consumo_posterior(db, anterior):
    # Sem hora ou data confiável, preservar o custo em caso de dúvida.
    return bool(db.q("""SELECT 1 FROM itens_saida i JOIN saidas s ON i.saida_id=s.id
                       WHERE i.produto_id=? AND i.qtd>0
                       AND (date(?) IS NULL OR date(s.data_hora) IS NULL
                            OR date(s.data_hora)>=date(?)) LIMIT 1""",
                     (anterior["produto_id"], anterior["emissao"], anterior["emissao"])))


def vincular(db, fornecedor, codigo, pid, fator):
    db.execute("INSERT OR REPLACE INTO vinculos VALUES (?,?,?,?)",
               (fornecedor, codigo, pid, fator))


def salvar_item(db, nid, iid, r, pid):
    with db.transacao():
        fornecedor = nota(db, nid)["fornecedor"]
        codigo = r["cod_forn"].strip()
        vinc = db.q("SELECT * FROM vinculos WHERE fornecedor=? AND cod_forn=?", (fornecedor, codigo))
        if not pid and vinc:
            pid = vinc[0]["produto_id"]
        fator = numero(r["fator"], vinc[0]["fator"] if vinc else 1.0)
        qtd = numero(r["qtd"], 0.0)
        estoque = numero(r["qtd_estoque"], calcular_quantidade_estoque(qtd, fator))
        total = numero(r["valor_total"])
        custo = calcular_valor_unitario_estoque(total, estoque)
        validar_medidas(qtd, fator, estoque, total, custo)
        dados = (codigo, r["descricao"].strip(), qtd, r["unidade"].strip(), pid, fator, estoque, total)
        if iid:
            anterior = item(db, nid, iid)
            if consumo_posterior(db, anterior):
                custo = anterior["valor_unit"]
            db.execute("""UPDATE itens SET cod_forn=?, descricao=?, qtd=?, unidade=?,
                          produto_id=?, fator=?, qtd_estoque=?, valor_total=?, valor_unit=?
                          WHERE id=?""", dados + (custo, iid))
            conferir_saldo(db, anterior["produto_id"])
        else:
            iid = db.execute("""INSERT INTO itens
                (cod_forn,descricao,qtd,unidade,produto_id,fator,qtd_estoque,valor_total,nota_id)
                VALUES (?,?,?,?,?,?,?,?,?)""", dados + (nid,)).lastrowid
        if pid and codigo:
            vincular(db, fornecedor, codigo, pid, fator)
        return iid


def criar_produto(db, nid, iid, r):
    destinacao = r["destinacao"]
    preco = preco_formulario(destinacao, r.get("preco_venda"))
    with db.transacao():
        it = item(db, nid, iid)
        pid = db.servico_produtos.criar_produto(
            **dados_produto(r, preco), finalidade=finalidade(destinacao))
        fator = it["fator"] or 1.0
        estoque = calcular_quantidade_estoque(it["qtd"], fator)
        custo = calcular_valor_unitario_estoque(it["valor_total"], estoque)
        validar_medidas(it["qtd"] or 0, fator, estoque, it["valor_total"], custo)
        if consumo_posterior(db, it):
            custo = it["valor_unit"]
        db.execute("UPDATE itens SET produto_id=?, qtd_estoque=?, valor_unit=? WHERE id=?",
                   (pid, estoque, custo, iid))
        conferir_saldo(db, it["produto_id"])
        vincular(db, it["forn"], it["cod_forn"], pid, fator)
        return pid
