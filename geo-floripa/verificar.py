"""Teste de portabilidade e consistência espacial para o recorte original."""
from pathlib import Path
from qgis.core import QgsApplication, QgsProject, QgsCoordinateTransform

def verificar():
    projeto = QgsProject()
    assert projeto.read(str(Path(__file__).resolve().with_name('Floripa.qgs')))
    assert projeto.crs().authid() == 'EPSG:31982'
    pontos, area = [projeto.mapLayersByName(n)[0] for n in ('municipios', 'raio')]
    assert pontos.isValid() and area.isValid()
    assert pontos.featureCount() == 9 and area.featureCount() == 1
    disco = next(area.getFeatures()).geometry()
    assert disco.isGeosValid()
    tr = QgsCoordinateTransform(area.crs(), projeto.crs(), projeto)
    disco.transform(tr)
    assert abs(disco.area()/1e6 - 1256.637) < 0.1
    centros = {f['nome']: f for f in pontos.getFeatures()}
    assert len(centros) == 9
    ref = tr.transform(centros['Florianópolis'].geometry().asPoint())
    dentro = set()
    for nome, f in centros.items():
        geom = f.geometry()
        geom.transform(tr)
        assert abs(geom.asPoint().distance(ref) - 1000*f['km']) < 1
        if nome != 'Florianópolis' and disco.contains(geom):
            dentro.add(nome)
        assert f['classe'] == ('referencia' if nome == 'Florianópolis' else 'dentro' if nome in dentro else 'fora')
    assert dentro == {'São José', 'Palhoça', 'Biguaçu'}
    print('OK. Duas camadas válidas, nove pontos, área e distâncias conferidas.')
    projeto.clear()

if __name__ == '__main__':
    externo = QgsApplication.instance() is None
    if externo:
        app = QgsApplication([], False)
        app.initQgis()
    verificar()
    if externo:
        app.exitQgis()
