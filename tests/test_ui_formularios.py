import unittest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QScrollArea
from apresentacao.cadastro import Produto
from apresentacao.formulario import Formulario
from teste_qt import app


class Formularios(unittest.TestCase):
    def test_condicionais_e_previa(self):
        for chave in ("hotel", "restaurante"):
            d = Produto(None, (None,None,chave))
            self.addCleanup(d.deleteLater)
            self.assertFalse(d.campos["preco_venda"].isEnabled())
            d.campos["destinacao"].setCurrentText("Revenda")
            self.assertTrue(d.campos["preco_venda"].isEnabled())
            d.campos["qtd"].setText("3")
            d.campos["fator"].setText("4")
            self.assertIn("12", d.previa.text())

    def test_cancelar(self):
        d = Produto(None, None)
        d.show()
        d.acoes.itemAt(0).widget().click()
        self.assertFalse(d.result())
        self.assertFalse(d.isVisible())
        d.deleteLater()

    def test_roda_do_mouse(self):
        d = Formulario(None, "Longo", None, [(str(i),str(i),"") for i in range(50)])
        self.addCleanup(d.deleteLater)
        d.show()
        app.processEvents()
        area = d.findChild(QScrollArea)
        pos = QPoint(20,20)
        evento = QWheelEvent(QPointF(pos), QPointF(area.viewport().mapToGlobal(pos)), QPoint(),
            QPoint(0,-120), Qt.NoButton, Qt.NoModifier, Qt.ScrollUpdate, False)
        app.sendEvent(area.viewport(),evento)
        self.assertGreater(area.verticalScrollBar().value(),0)
        d.close()
