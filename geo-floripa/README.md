# Geo Floripa · Proximidade entre pontos municipais

**Quais dos oito pontos selecionados ficam a até 20 km do ponto de referência de Florianópolis?**

São José (9,0 km), Palhoça (13,3 km) e Biguaçu (15,6 km) ficam dentro do raio. Antônio Carlos (23,1 km) é o primeiro ponto fora dele. Assim, aumentar o raio de 20 para 25 km inclui apenas Antônio Carlos. Santo Amaro da Imperatriz fica a 25,155 km, logo acima do novo limite.

![Mapa em escala com os nove pontos, raio de 20 km e ranking de distâncias](mapa.svg)

[Distâncias em CSV](distancias.csv) · [Mapa vetorial](mapa.svg) · [Código Python](analisar.py) · [Teste espacial](verificar.py)

## Como explorar

1. Baixe o [ZIP do repositório](https://github.com/nanarii1/nanarii1/archive/refs/heads/main.zip), extraia e abra a pasta geo-floripa.
2. Abra **Floripa.qgs** no QGIS mantendo os dois GeoJSON na mesma pasta. A camada municipios contém os pontos. A camada raio contém o polígono de 20 km.
3. Na tabela de atributos de municipios, ordene o campo km. Use a expressão `"classe" = 'dentro'` para selecionar os três pontos.
4. Para simular 25 km sem editar arquivos, selecione por expressão `"km" > 0 AND "km" <= 25`. O resultado esperado é quatro pontos.

## Método

- [pontos.csv](pontos.csv) contém um recorte manual de nove registros do [CSV de municípios brasileiros de kelvins](https://github.com/kelvins/municipios-brasileiros/blob/main/csv/municipios.csv). O código IBGE identifica cada registro. A seleção serve para um exercício local e não delimita uma região administrativa.
- O script verifica códigos duplicados e coordenadas fora do recorte. Adota WGS 84 (EPSG:4326) como hipótese de entrada para longitude e latitude em graus, nessa ordem ao criar o ponto. A tabela consultada não explicita o datum.
- A reprojeção para SIRGAS 2000 / UTM zona 22S (EPSG:31982) permite calcular distâncias planas em metros. O raio de 20 km é um cenário exploratório. A classificação compara a distância sem arredondamento com 20.000 m e exclui Florianópolis da contagem.
- O mapa SVG usa as mesmas coordenadas projetadas. Os GeoJSON são exportados em longitude e latitude para interoperabilidade. O QGIS os exibe na projeção do projeto.

## Reprodução e checagem

Testado no QGIS 3.40.6 com PyQGIS. Em uma cópia da pasta, com o projeto fechado, execute no terminal com Python do QGIS disponível (por exemplo, o shell OSGeo4W no Windows ou Python do sistema com python3-qgis no Linux).

```sh
python analisar.py
python verificar.py
```

No Linux sem interface gráfica, use `QT_QPA_PLATFORM=offscreen /usr/bin/python3 analisar.py` e repita para verificar.py. O primeiro script recria as saídas. O segundo reabre o projeto, verifica as camadas, a área do círculo e as distâncias e compara a classificação com um teste de ponto em polígono. Os testes usam o recorte original de 20 km.

## Limites de interpretação

Cada coordenada representa um ponto associado a um município. A posição desse ponto não determina quanto do território fica dentro do círculo. Pontes, relevo e rede viária podem alterar bastante a distância percorrida. Para estudar acesso real, seria preciso escolher endereços de origem e destino e calcular rotas.

Projeto de portfólio desenvolvido com apoio de IA.
