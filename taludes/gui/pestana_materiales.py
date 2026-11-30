from PySide6.QtWidgets import QWidget


class PestanaMateriales(QWidget):
    def __init__(self, documento, mensaje):
        super().__init__()
        self.documento = documento
        self.mensaje = mensaje
