import os
import json
import gzip
import tempfile
import unicodedata
import urllib.request

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (
    QAction, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox, QProgressBar, QCheckBox, QLineEdit
)

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsVectorFileWriter,
    QgsCoordinateTransformContext
)


class BRASADialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("BRASA - Buscador de Limites IBGE")
        self.setMinimumWidth(640)
        self.setMinimumHeight(600)

        layout = QVBoxLayout()

        titulo = QLabel("BRASA - Buscador de Limites IBGE")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(titulo)

        subtitulo = QLabel("Desenvolvido por Jhosyton Correia Chaves")
        subtitulo.setStyleSheet("font-size: 12px;")
        layout.addWidget(subtitulo)

        layout.addWidget(QLabel("Tipo de limite territorial:"))

        self.combo_tipo = QComboBox()
        self.combo_tipo.addItem("Municípios", "municipios")
        self.combo_tipo.addItem("Estados", "estados")
        self.combo_tipo.addItem("Grandes Regiões", "regioes")
        self.combo_tipo.addItem("Regiões Geográficas Imediatas", "regioes-imediatas")
        self.combo_tipo.addItem("Regiões Geográficas Intermediárias", "regioes-intermediarias")
        layout.addWidget(self.combo_tipo)

        layout.addWidget(QLabel("Estado / UF:"))

        self.combo_uf = QComboBox()
        self.ufs = [
            ("AC", "Acre"), ("AL", "Alagoas"), ("AP", "Amapá"), ("AM", "Amazonas"),
            ("BA", "Bahia"), ("CE", "Ceará"), ("DF", "Distrito Federal"),
            ("ES", "Espírito Santo"), ("GO", "Goiás"), ("MA", "Maranhão"),
            ("MT", "Mato Grosso"), ("MS", "Mato Grosso do Sul"), ("MG", "Minas Gerais"),
            ("PA", "Pará"), ("PB", "Paraíba"), ("PR", "Paraná"), ("PE", "Pernambuco"),
            ("PI", "Piauí"), ("RJ", "Rio de Janeiro"), ("RN", "Rio Grande do Norte"),
            ("RS", "Rio Grande do Sul"), ("RO", "Rondônia"), ("RR", "Roraima"),
            ("SC", "Santa Catarina"), ("SP", "São Paulo"), ("SE", "Sergipe"),
            ("TO", "Tocantins")
        ]

        for sigla, nome in self.ufs:
            self.combo_uf.addItem(f"{sigla} - {nome}", sigla)

        layout.addWidget(self.combo_uf)

        self.btn_carregar = QPushButton("Carregar limites disponíveis")
        layout.addWidget(self.btn_carregar)

        layout.addWidget(QLabel("Pesquisar:"))

        self.campo_pesquisa = QLineEdit()
        self.campo_pesquisa.setPlaceholderText("Digite parte do nome...")
        layout.addWidget(self.campo_pesquisa)

        layout.addWidget(QLabel("Itens disponíveis:"))

        self.lista_itens = QListWidget()
        self.lista_itens.setSelectionMode(QListWidget.MultiSelection)
        layout.addWidget(self.lista_itens)

        linha_selecao = QHBoxLayout()
        self.btn_todos = QPushButton("Selecionar visíveis")
        self.btn_limpar = QPushButton("Limpar seleção")
        linha_selecao.addWidget(self.btn_todos)
        linha_selecao.addWidget(self.btn_limpar)
        layout.addLayout(linha_selecao)

        layout.addWidget(QLabel("Formato de saída:"))

        self.combo_formato = QComboBox()
        self.combo_formato.addItems([
            "GeoPackage (.gpkg)",
            "Shapefile (.shp)",
            "KML (.kml)"
        ])
        layout.addWidget(self.combo_formato)

        self.check_adicionar = QCheckBox("Adicionar resultado ao projeto")
        self.check_adicionar.setChecked(True)
        layout.addWidget(self.check_adicionar)

        self.barra = QProgressBar()
        self.barra.setValue(0)
        layout.addWidget(self.barra)

        linha_botoes = QHBoxLayout()
        self.btn_baixar = QPushButton("Baixar selecionados")
        self.btn_fechar = QPushButton("Fechar")
        linha_botoes.addWidget(self.btn_baixar)
        linha_botoes.addWidget(self.btn_fechar)
        layout.addLayout(linha_botoes)

        self.setLayout(layout)


class BRASAPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dialog = None
        self.itens = []

    def initGui(self):
        self.action = QAction("BRASA - Buscador de Limites IBGE", self.iface.mainWindow())
        self.action.triggered.connect(self.abrir_dialogo)

        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("BRASA", self.action)

    def unload(self):
        self.iface.removeToolBarIcon(self.action)
        self.iface.removePluginMenu("BRASA", self.action)

    def abrir_dialogo(self):
        self.dialog = BRASADialog(self.iface.mainWindow())

        self.dialog.btn_carregar.clicked.connect(self.carregar_itens)
        self.dialog.btn_todos.clicked.connect(self.selecionar_visiveis)
        self.dialog.btn_limpar.clicked.connect(self.limpar_selecao)
        self.dialog.btn_baixar.clicked.connect(self.baixar_selecionados)
        self.dialog.btn_fechar.clicked.connect(self.dialog.close)
        self.dialog.campo_pesquisa.textChanged.connect(self.filtrar_itens)
        self.dialog.combo_tipo.currentIndexChanged.connect(self.atualizar_interface)

        self.atualizar_interface()
        self.dialog.show()

    def atualizar_interface(self):
        tipo = self.dialog.combo_tipo.currentData()

        self.dialog.combo_uf.setEnabled(tipo not in ["estados", "regioes"])
        self.dialog.lista_itens.clear()
        self.dialog.campo_pesquisa.clear()
        self.dialog.barra.setValue(0)

    def normalizar_nome(self, texto):
        texto = texto.lower().strip()
        texto = unicodedata.normalize("NFD", texto)
        texto = texto.encode("ascii", "ignore").decode("utf-8")
        texto = texto.replace(" ", "_").replace("-", "_").replace("/", "_")
        return texto

    def normalizar_busca(self, texto):
        texto = texto.lower().strip()
        texto = unicodedata.normalize("NFD", texto)
        texto = texto.encode("ascii", "ignore").decode("utf-8")
        return texto

    def baixar_json(self, url):
        req = urllib.request.Request(
            url,
            headers={
                "Accept-Encoding": "gzip",
                "User-Agent": "BRASA-QGIS-Plugin"
            }
        )

        with urllib.request.urlopen(req) as response:
            dados = response.read()

            if response.info().get("Content-Encoding") == "gzip":
                dados = gzip.decompress(dados)

            return json.loads(dados.decode("utf-8"))

    def url_lista(self, tipo, uf):
        base = "https://servicodados.ibge.gov.br/api/v1/localidades"

        if tipo == "municipios":
            return f"{base}/estados/{uf}/municipios"
        if tipo == "estados":
            return f"{base}/estados"
        if tipo == "regioes":
            return f"{base}/regioes"
        if tipo == "regioes-imediatas":
            return f"{base}/estados/{uf}/regioes-imediatas"
        if tipo == "regioes-intermediarias":
            return f"{base}/estados/{uf}/regioes-intermediarias"

        raise Exception("Tipo de limite não reconhecido.")

    def tipo_malha(self, tipo):
        mapa = {
            "municipios": "municipios",
            "estados": "estados",
            "regioes": "regioes",
            "regioes-imediatas": "regioes-imediatas",
            "regioes-intermediarias": "regioes-intermediarias",
        }

        if tipo not in mapa:
            raise Exception("Tipo de malha não reconhecido.")

        return mapa[tipo]

    def carregar_itens(self):
        try:
            tipo = self.dialog.combo_tipo.currentData()
            uf = self.dialog.combo_uf.currentData()

            url = self.url_lista(tipo, uf)
            self.itens = self.baixar_json(url)

            self.dialog.lista_itens.clear()
            self.dialog.campo_pesquisa.clear()

            for item_api in self.itens:
                nome = item_api.get("nome", "sem_nome")
                codigo = item_api.get("id", "")

                item_lista = QListWidgetItem(f"{nome} - {codigo}")
                item_lista.setData(Qt.UserRole, item_api)
                self.dialog.lista_itens.addItem(item_lista)

            QMessageBox.information(
                self.dialog,
                "BRASA",
                f"{len(self.itens)} item(ns) carregado(s)."
            )

        except Exception as e:
            QMessageBox.critical(self.dialog, "Erro ao carregar limites", str(e))

    def filtrar_itens(self):
        termo = self.normalizar_busca(self.dialog.campo_pesquisa.text())

        for i in range(self.dialog.lista_itens.count()):
            item = self.dialog.lista_itens.item(i)
            texto = self.normalizar_busca(item.text())
            item.setHidden(termo not in texto)

    def selecionar_visiveis(self):
        for i in range(self.dialog.lista_itens.count()):
            item = self.dialog.lista_itens.item(i)
            if not item.isHidden():
                item.setSelected(True)

    def limpar_selecao(self):
        self.dialog.lista_itens.clearSelection()

    def baixar_selecionados(self):
        itens = self.dialog.lista_itens.selectedItems()

        if not itens:
            QMessageBox.warning(self.dialog, "BRASA", "Selecione pelo menos um item.")
            return

        pasta_saida = QFileDialog.getExistingDirectory(
            self.dialog,
            "Escolha a pasta para salvar os arquivos"
        )

        if not pasta_saida:
            return

        formato = self.dialog.combo_formato.currentText()

        if formato.startswith("GeoPackage"):
            extensao = "gpkg"
            driver = "GPKG"
        elif formato.startswith("Shapefile"):
            extensao = "shp"
            driver = "ESRI Shapefile"
        else:
            extensao = "kml"
            driver = "KML"

        tipo = self.dialog.combo_tipo.currentData()
        tipo_malha = self.tipo_malha(tipo)

        self.dialog.barra.setMaximum(len(itens))
        self.dialog.barra.setValue(0)

        try:
            for indice, item_lista in enumerate(itens, start=1):
                item_api = item_lista.data(Qt.UserRole)

                codigo = item_api.get("id")
                nome = item_api.get("nome", "sem_nome")
                nome_limpo = self.normalizar_nome(nome)

                url_malha = (
                    f"https://servicodados.ibge.gov.br/api/v3/malhas/{tipo_malha}/{codigo}"
                    "?formato=application/vnd.geo+json&qualidade=maxima"
                )

                geojson = self.baixar_json(url_malha)

                temp_geojson = os.path.join(
                    tempfile.gettempdir(),
                    f"brasa_{tipo}_{nome_limpo}_{codigo}.geojson"
                )

                with open(temp_geojson, "w", encoding="utf-8") as f:
                    json.dump(geojson, f)

                layer = QgsVectorLayer(temp_geojson, nome, "ogr")

                if not layer.isValid():
                    raise Exception(f"Erro ao carregar limite de {nome}")

                saida = os.path.join(
                    pasta_saida,
                    f"brasa_{tipo}_{nome_limpo}_{codigo}_ibge_original.{extensao}"
                )

                options = QgsVectorFileWriter.SaveVectorOptions()
                options.driverName = driver
                options.fileEncoding = "UTF-8"

                erro = QgsVectorFileWriter.writeAsVectorFormatV3(
                    layer,
                    saida,
                    QgsCoordinateTransformContext(),
                    options
                )

                if erro[0] != QgsVectorFileWriter.NoError:
                    raise Exception(f"Erro ao salvar {nome}: {erro}")

                if self.dialog.check_adicionar.isChecked():
                    camada_final = QgsVectorLayer(saida, nome, "ogr")
                    QgsProject.instance().addMapLayer(camada_final)

                self.dialog.barra.setValue(indice)

            QMessageBox.information(
                self.dialog,
                "BRASA",
                f"{len(itens)} limite(s) baixado(s) com sucesso no SRC original do IBGE."
            )

        except Exception as e:
            QMessageBox.critical(self.dialog, "Erro ao baixar limites", str(e))
