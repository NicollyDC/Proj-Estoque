"""Medições de janelas mapeadas. Um processo Qt por tamanho."""
from collections import defaultdict
from contextlib import closing
from time import perf_counter as agora, process_time, sleep
from benchmark import describe, memory
from apresentacao.cenario import laboratorio, leitura
from dados.consulta_gerencial import consultar_gerencial
from relatorios.gerencial import transformar, filtrar_dados_relatorio, resumir_dados


def executar(inicio, n):
    serie = defaultdict(list)
    print("Qt", n, flush=True)
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from apresentacao.gerencial import Gerencial
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    from apresentacao.tema import aplicar
    aplicar(app)
    atualizar = app.processEvents
    pronto = agora() - inicio
    with laboratorio(n) as bases, closing(leitura(bases["hotel"])) as con:
        for ciclo in range(20):
            # Isolar as fases sem alterar o cursor em streaming usado nas telas.
            t = agora()
            produtos, compras, fornecedores, ajustes = consultar_gerencial(con)
            compras = list(compras)
            fornecedores = list(fornecedores)
            serie["consulta"].append((agora()-t)*1000)
            t = agora()
            rows = filtrar_dados_relatorio(transformar(produtos, compras, fornecedores, ajustes))
            total = resumir_dados(rows)
            serie["processamento"].append((agora()-t)*1000)
            assert total["quantidade_produtos"] == n
            del produtos, compras, fornecedores, ajustes, rows
            batidas = []
            primeira = []
            completa = []

            def pulso():
                batidas.append(agora())

            cpu = process_time()
            t = agora()
            pulso()
            timer = QTimer()
            timer.timeout.connect(pulso)
            timer.start(10)
            w = Gerencial(bases["hotel"], "Hotel")
            def pintar():
                if not primeira:
                    primeira.append(agora())
                if w.completo and not completa:
                    completa.append(agora())
            w.tabela.pintada.connect(pintar)
            w.show()
            while not completa or w.tarefa is not None:
                atualizar()
                if agora()-t > 12:
                    w.close()
                    raise RuntimeError(w.estado.text())
                sleep(.001)
            assert w.modelo.rowCount() == n
            timer.stop()
            pulso()
            serie["cpu_ms"].append(1000*(process_time()-cpu))
            serie["primeira"].append(1000*(primeira[0]-t))
            serie["completa"].append(1000*(completa[0]-t))
            serie["ram_MiB"].append(memory())
            serie["maior_intervalo"].append(1000*max(b-a for a,b in zip(batidas,batidas[1:])))
            if ciclo == 0:
                print("inicio_ate_primeira_ms", round(1000*pronto+serie["primeira"][0], 2), flush=True)
            w.hide()
            atualizar()
            t = agora()
            w.show()
            w.tabela.viewport().repaint()
            atualizar()
            serie["retorno"].append(1000*(agora()-t))
            w.close()
            w.deleteLater()
            from PySide6.QtCore import QEvent
            app.sendPostedEvents(None, QEvent.DeferredDelete)
            atualizar()
        for chave, valores in serie.items():
            describe(chave, valores)
