"""Execute no ambiente Python do QGIS ou no editor do console Python do QGIS."""
import csv
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

from qgis.core import (
    QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsGeometry, QgsPointXY, QgsProject, QgsVectorLayer, QgsMarkerSymbol,
    QgsFillSymbol, QgsPalLayerSettings, QgsVectorLayerSimpleLabeling,
    QgsTextFormat, QgsTextBufferSettings, QgsReferencedRectangle
)

BASE = Path(__file__).resolve().parent
REFERENCIA = '4205407'
RAIO = 20000


def analisar(projeto):
    origem = QgsCoordinateReferenceSystem('EPSG:4326')
    destino = QgsCoordinateReferenceSystem('EPSG:31982')
    projeto.setCrs(destino)
    transformar = QgsCoordinateTransform(origem, destino, projeto)
    pontos = {}
    with (BASE / 'pontos.csv').open(encoding='utf-8-sig') as arquivo:
        for r in csv.DictReader(arquivo):
            codigo = r['codigo_ibge']
            x, y = float(r['longitude']), float(r['latitude'])
            if codigo in pontos or not (-49 < x < -48 and -28 < y < -27):
                raise ValueError('Código repetido ou coordenadas fora do recorte: ' + codigo)
            pontos[codigo] = (r['nome'], transformar.transform(QgsPointXY(x, y)))
    centro = pontos[REFERENCIA][1]
    linhas = []
    for codigo, (nome, p) in pontos.items():
        dx, dy = p.x() - centro.x(), p.y() - centro.y()
        metros = math.hypot(dx, dy)
        grupo = 'referencia' if codigo == REFERENCIA else ('dentro' if metros <= RAIO else 'fora')
        linhas.append((metros, codigo, nome, grupo, dx, dy))
    linhas.sort()
    with (BASE / 'distancias.csv').open('w', encoding='utf8', newline='') as saida:
        writer = csv.writer(saida, lineterminator='\n')
        writer.writerow(['codigo_ibge', 'nome', 'km', 'classe'])
        for metros, codigo, nome, grupo, dx, dy in linhas:
            writer.writerow([codigo, nome, f'{metros/1000:.3f}', grupo])

    voltar = QgsCoordinateTransform(destino, origem, projeto)
    def salvar(nome, itens):
        features = []
        for geom, props in itens:
            geom.transform(voltar)
            features.append(dict(type='Feature', properties=props, geometry=json.loads(geom.asJson(7))))
        caminho = BASE / (nome + '.geojson')
        caminho.write_text(json.dumps(dict(type='FeatureCollection', features=features),
                                      ensure_ascii=False) + '\n', encoding='utf8')
        camada = QgsVectorLayer(str(caminho), nome, 'ogr')
        if not camada.isValid():
            raise RuntimeError(nome)
        projeto.addMapLayer(camada)
        return camada

    disco = QgsGeometry.fromPointXY(centro).buffer(RAIO, 90)
    projeto.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(
        disco.boundingBox().buffered(14500), destino))
    area = salvar('raio', [(disco, {'raio_m': RAIO})])
    area.renderer().setSymbol(QgsFillSymbol.createSimple(
        {'color': '#d9f3ee', 'outline_color': '#258982', 'outline_style': 'dash'}))
    camada = salvar('municipios', [
        (QgsGeometry.fromPointXY(pontos[c][1]), dict(codigo_ibge=c, nome=n, km=round(m/1000, 3), classe=g))
        for m, c, n, g, _, _ in linhas])
    camada.renderer().setSymbol(QgsMarkerSymbol.createSimple(
        {'color': '#163653', 'outline_color': 'white', 'size': '3.2'}))
    rotulo = QgsPalLayerSettings()
    rotulo.fieldName = 'nome'
    formato = QgsTextFormat()
    formato.setSize(9)
    halo = QgsTextBufferSettings()
    halo.setEnabled(True)
    halo.setSize(1)
    formato.setBuffer(halo)
    rotulo.setFormat(formato)
    camada.setLabeling(QgsVectorLayerSimpleLabeling(rotulo))
    camada.setLabelsEnabled(True)
    if not projeto.write(str(BASE / 'Floripa.qgs')):
        raise RuntimeError('Erro ao gravar o projeto')
    return linhas


def mapa(linhas):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="790" viewBox="0 0 1080 790">',
           '<rect width="1080" height="790" fill="#f5f8fa"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#15344b">']
    def texto(x, y, s, tamanho=16, peso=400, cor='#15344b', ancora='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{tamanho}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}">{escape(s)}</text>')
    texto(40, 44, 'SANTA CATARINA    /    ANÁLISE DE PROXIMIDADE', 15, 700, '#10736d')
    texto(40, 92, 'Quais pontos ficam a até 20 km de Florianópolis?', 34, 700)
    texto(40, 125, 'Distância em linha reta entre pontos de referência municipais', 19)
    cx, cy, escala = 441, 495, 10
    svg.append(f'<circle cx="{cx}" cy="{cy}" r="{RAIO*escala/1000}" fill="#d9f3ee" stroke="#258982" stroke-dasharray="6 5"/>')
    texto(42, 193, 'N', 17, 700)
    svg.append('<path d="M49 202l-8 26 8-6 8 6z" fill="#15344b"/>')
    svg.append('<rect x="685" y="163" width="360" height="534" rx="14" fill="white"/>')
    cores = {'referencia':'#15344b', 'dentro':'#007568', 'fora':'#aa4527'}
    pos = {'4205407':(14,6),'4216602':(-14,5),'4211900':(15,7),'4202305':(14,6),
           '4215703':(14,-10),'4201208':(-14,6),'4206009':(-12,-7),
           '4200606':(-10,29),'4217253':(14,6)}
    for i, (m, c, n, grupo, dx, dy) in enumerate(linhas):
        x, y = cx + dx*escala/1000, cy - dy*escala/1000
        a, b = pos[c]
        cor = cores[grupo]
        svg.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{cor}" stroke="white" stroke-width="2"/>')
        texto(x+a, y+b, n, 15, 700, cor, 'end' if a < 0 else 'start')
        if i:
            texto(707, 238+i*41, n, 16, 400, cor)
            texto(1021, 238+i*41, f'{m/1000:.1f}'.replace('.',','), 17, 700, cor, 'end')
    total = sum(r[3]=='dentro' for r in linhas)
    texto(707, 203, f'{total} de {len(linhas)-1} dentro do raio', 23, 700)
    texto(707, 237, 'PONTO MUNICIPAL', 13, 700)
    texto(1021, 237, 'KM', 13, 700, ancora='end')
    texto(707, 628, '●  Até 20 km', 16, 700, cores['dentro'])
    texto(707, 663, '●  Acima de 20 km', 16, 700, cores['fora'])
    svg.append('<path d="M43 678v8h100v-8" stroke="#15344b" stroke-width="3" fill="none"/>')
    texto(68, 672, '10 km', 15)
    texto(40, 740, 'Pontos de referência não representam limites municipais, trajetos ou tempo de deslocamento.', 16, 700)
    texto(40, 769, 'Fonte  kelvins/municipios-brasileiros   •   SIRGAS 2000 / UTM 22S   •   Norte da quadrícula', 14)
    (BASE / 'mapa.svg').write_text('\n'.join(svg + ['</g></svg>']), encoding='utf8')


def executar():
    projeto = QgsProject()
    linhas = analisar(projeto)
    mapa(linhas)
    projeto.clear()


if __name__ == '__main__':
    externo = QgsApplication.instance() is None
    if externo:
        app = QgsApplication([], False)
        app.initQgis()
    executar()
    if externo:
        app.exitQgis()
