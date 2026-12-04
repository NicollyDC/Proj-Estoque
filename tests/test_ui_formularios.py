import tkinter as tk
import unittest
from tkinter import ttk


class TestFormulariosVisuais(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from estoque_hotel.front import form as form_hotel
            from estoque_restaurante.front import form as form_restaurante
            from ui.design_system import instalar_roteador_rodinha
        except tk.TclError as erro:
            raise unittest.SkipTest(f"Tkinter indisponível neste ambiente: {erro}")
        cls.formularios = {
            "Hotel": form_hotel,
            "Restaurante": form_restaurante,
        }
        cls.raiz = tk._default_root or tk.Tk()
        cls.raiz.withdraw()
        instalar_roteador_rodinha(cls.raiz)

    @classmethod
    def tearDownClass(cls):
        if cls.raiz is not None:
            try:
                cls.raiz.destroy()
            except tk.TclError:
                pass

    @staticmethod
    def _descendentes(widget):
        for filho in widget.winfo_children():
            yield filho
            yield from TestFormulariosVisuais._descendentes(filho)

    def _abrir_e_enviar(self, formulario, destinacao, cancelar=False):
        raiz = self.raiz
        raiz.withdraw()
        chamadas_extra = []
        erros_callback = []
        campos = [
            ("nome", "Nome do produto", "entry", None),
            ("destinacao", "Destinação", "combo_ro", ("Revenda", "Uso e Consumo")),
            ("preco_venda", "Preço de venda", "entry", None),
        ]

        def extra_content(area, linha):
            chamadas_extra.append(linha)
            ttk.Label(area, text="Seção adicional de estoque").grid(
                row=linha, column=0, columnspan=2, sticky="w"
            )

        def concluir():
            try:
                janela = next(
                    item for item in raiz.winfo_children()
                    if isinstance(item, tk.Toplevel)
                )
                controles = {
                    getattr(widget, "_proj_form_field", None): widget
                    for widget in self._descendentes(janela)
                    if getattr(widget, "_proj_form_field", None)
                }
                combo = controles["destinacao"]
                preco = controles["preco_venda"]
                combo.current(0 if destinacao == "Revenda" else 1)
                raiz.update_idletasks()
                if destinacao == "Revenda":
                    self.assertEqual(preco.winfo_manager(), "grid")
                    preco.insert(0, "12,50")
                else:
                    self.assertEqual(preco.winfo_manager(), "")
                texto_botao = "Cancelar" if cancelar else "Salvar"
                botao = next(
                    widget for widget in self._descendentes(janela)
                    if isinstance(widget, ttk.Button)
                    and widget.cget("text").replace("✓  ", "") == texto_botao
                )
                botao.invoke()
            except BaseException as erro:
                erros_callback.append(erro)
                try:
                    raiz.destroy()
                except tk.TclError:
                    pass

        raiz.after(100, concluir)
        try:
            resultado = formulario(
                raiz,
                "Produto",
                campos,
                {"nome": "Produto de teste", "destinacao": "", "preco_venda": ""},
                extra_content=extra_content,
                conditional_fields={"preco_venda": ("destinacao", "Revenda")},
            )
        finally:
            try:
                raiz.withdraw()
            except tk.TclError:
                pass
        if erros_callback:
            raise erros_callback[0]
        self.assertEqual(chamadas_extra, [len(campos)])
        return resultado

    def test_campos_condicionais_e_conteudo_extra_nos_dois_modulos(self):
        for estabelecimento, formulario in self.formularios.items():
            with self.subTest(estabelecimento=estabelecimento):
                revenda = self._abrir_e_enviar(formulario, "Revenda")
                consumo = self._abrir_e_enviar(formulario, "Uso e Consumo")
                self.assertEqual(revenda["preco_venda"], "12,50")
                self.assertEqual(consumo["preco_venda"], "")

    def test_cancelar_fecha_sem_retornar_valores(self):
        resultado = self._abrir_e_enviar(
            self.formularios["Hotel"], "Uso e Consumo", cancelar=True
        )
        self.assertIsNone(resultado)

    def test_roda_do_mouse_roda_formulario_longo_sob_o_cursor(self):
        erros_callback = []
        self.raiz.geometry("1x1+0+0")
        self.raiz.deiconify()
        campos = [
            (f"campo_{i}", f"Campo {i}", "entry", None)
            for i in range(24)
        ]

        def fechar_com_rodinha():
            try:
                janela = next(
                    item for item in self.raiz.winfo_children()
                    if isinstance(item, tk.Toplevel)
                )
                canvas = next(
                    widget for widget in self._descendentes(janela)
                    if isinstance(widget, tk.Canvas)
                )
                entrada = next(
                    widget for widget in self._descendentes(janela)
                    if isinstance(widget, ttk.Entry)
                )
                self.raiz.update_idletasks()
                antes = canvas.yview()[0]
                raiz_x = entrada.winfo_rootx() + 8
                raiz_y = entrada.winfo_rooty() + 8
                localizar = self.raiz.winfo_containing
                self.raiz.winfo_containing = lambda _x, _y: entrada
                try:
                    entrada.event_generate(
                        "<MouseWheel>", delta=-120,
                        rootx=raiz_x,
                        rooty=raiz_y,
                    )
                finally:
                    self.raiz.winfo_containing = localizar
                self.raiz.update_idletasks()
                depois = canvas.yview()[0]
                self.assertGreater(
                    depois, antes,
                    f"antes={antes}, depois={depois}, bbox={canvas.bbox('all')}, "
                    f"canvas_h={canvas.winfo_height()}, top={janela.winfo_ismapped()}",
                )
                botao = next(
                    widget for widget in self._descendentes(janela)
                    if isinstance(widget, ttk.Button)
                    and widget.cget("text") == "Cancelar"
                )
                botao.invoke()
            except BaseException as erro:
                erros_callback.append(erro)
                try:
                    self.raiz.destroy()
                except tk.TclError:
                    pass

        self.raiz.after(100, fechar_com_rodinha)
        self.formularios["Hotel"](
            self.raiz, "Formulário extenso", campos
        )
        if erros_callback:
            raise erros_callback[0]


if __name__ == "__main__":
    unittest.main()
