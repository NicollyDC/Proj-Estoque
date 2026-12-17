"""Ensaios descartáveis, acionados somente pelo executor isolado."""
from time import perf_counter as agora, sleep
from collections import defaultdict
from contextlib import closing
from benchmark import describe, memory
import gc


def analisar():
    from apresentacao.cenario import laboratorio, leitura
    from relatorios.gerencial import obter_dados_relatorio, primeira_pagina
    class ComUniao:
        def __init__(self, con):
            self.con = con

        def execute(self, sql, params=()):
            cursor = self.con.execute(sql.replace(" UNION ALL\n", " UNION\n"), params)
            return cursor.fetchall() if " UNION ALL\n" in sql else cursor

    tempos = defaultdict(list)
    with laboratorio(10000) as arquivos, closing(leitura(arquivos["hotel"])) as con:
        for i in range(10):
            for k, banco in (("normal",ComUniao(con)), ("sem_uniao",con)):
                t = agora()
                r = obter_dados_relatorio(banco)
                tempos[k].append(1000*(agora()-t))
                if k == "normal":
                    base = r
                else:
                    assert r == base
            for n in (20,40):
                t = agora()
                assert primeira_pagina(con,n)==base[:n]
                tempos["pagina"+str(n)].append(1000*(agora()-t))
    for k, amostra in tempos.items():
        describe(k, amostra)


def executar(start, n, ciclos):
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import QEvent, QThread
    from apresentacao.acesso import Acesso
    from apresentacao.tema import aplicar
    from apresentacao.operacoes import sinteticas
    from dados import saidas
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    aplicar(app)
    tempos = defaultdict(list)

    def esperar(cond):
        limite = agora()+30
        while not cond():
            app.processEvents()
            sleep(.002)
            assert agora()<limite
        app.processEvents()

    def limpar():
        app.sendPostedEvents(None,QEvent.DeferredDelete)
        gc.collect()
        app.processEvents()

    with sinteticas(n, senha="somente-teste") as (bases, usuarios):
        a = Acesso(bases, usuarios)
        a.show()
        app.processEvents()
        t = agora()
        a.usuario.setText("laboratorio")
        a.senha.setText("somente-teste")
        a.enviar.click()
        esperar(lambda: a.tarefa is None)
        a.opcoes["hotel"].click()
        w = a.janela
        esperar(lambda: w.home.tarefa is None and w.fila.tarefa is None)
        assert w.home.tabela.model().rowCount()==10
        print("inicio_ms",n,round((agora()-start)*1000,2),round((agora()-t)*1000,2),flush=True)
        for i in range(ciclos):
            if i and i%20==0:
                w.alternar()
            for rota in ("produtos","notas","saidas","gerencial","inicio"):
                t = agora()
                estado = "recarga" if rota in w.invalidas else "cache" if rota in w.cache else "nova"
                w.exibir(rota)
                pagina = w.cache[rota][1]
                esperar(lambda: pagina.tarefa is None and w.fila.tarefa is None)
                assert pagina.tabela.model().rowCount()>0
                ms = 1000*(agora()-t)
                tempos[rota].append(ms)
                tempos[rota+"_"+estado].append(ms)
            if i%5 == 0:
                sid = bases.executar(w.sessao,w.chave,saidas.salvar,"Teste","uso e consumo")
                custo,_ = bases.executar(w.sessao,w.chave,saidas.custo_saldo,1)
                bases.executar(w.sessao,w.chave,saidas.adicionar,sid,1,1,custo)
                bases.executar(w.sessao,w.chave,saidas.excluir,sid)
                w.alterou()
                esperar(lambda: w.home.tarefa is None and w.fila.tarefa is None)
            if i in (1,9,19,39,49,79,99,199,299,ciclos-1):
                limpar()
                from apresentacao.tabelas import Modelo
                from apresentacao.tarefas import Tarefa
                objetos = gc.get_objects()
                print("modelos", sum(isinstance(o,Modelo) for o in objetos),
                      "tarefas", sum(isinstance(o,Tarefa) for o in objetos))
                import ctypes, sqlite3
                handles = ctypes.c_ulong()
                kernel = ctypes.windll.kernel32
                kernel.GetCurrentProcess.restype = ctypes.c_void_p
                kernel.GetProcessHandleCount.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))
                assert kernel.GetProcessHandleCount(kernel.GetCurrentProcess(), ctypes.byref(handles))
                conexoes = [o for o in objetos if isinstance(o, sqlite3.Connection)]
                abertas = 0
                for con in conexoes:
                    try:
                        _ = con.in_transaction
                    except sqlite3.ProgrammingError as erro:
                        if "closed" not in str(erro):
                            raise
                        continue
                    abertas += 1
                print("handles", handles.value, "conexoes_python", len(conexoes), "abertas", abertas)
                del conexoes
                con = None
                assert abertas == 0
                del objetos
                print("ciclo",i+1,"MiB",round(memory(),2),"threads",len(w.findChildren(QThread)),
                      "paginas",w.paginas.count(),flush=True)
        for k,v in tempos.items():
            describe(k,v)
        w.exibir("gerencial")
        w.relatorio.carregar()
        tarefa = w.relatorio.tarefa
        a.close()
        assert tarefa is not None and not tarefa.isRunning()
        limpar()
        assert not a.sessao.esta_logado()
        assert not any(t.isRunning() for t in app.findChildren(QThread))
