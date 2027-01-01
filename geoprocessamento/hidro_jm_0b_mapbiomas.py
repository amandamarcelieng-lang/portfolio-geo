# -*- coding: utf-8 -*-
"""Recorta o MapBiomas 1985 e 2024 (cobertura 30 m) sobre a bacia, lendo só o pedaço necessário.

Uso: python-qgis-ltr.bat -P -s hidro_jm_0b_mapbiomas.py PASTA_RECORTES PASTA_COM_AS_COPIAS
Fonte: pasta pública "MapBiomas Downloads" (Brazil > coverage > coverage-30m), indicada em
https://brasil.mapbiomas.org/en/iniciativas-e-produtos/cobertura-e-uso-da-terra/cobertura-30m/cobertura/
Antes de rodar, faça no seu Google Drive uma cópia de coverage_coverage-30m_1985.tif e _2024.tif com os nomes
temporario_mapbiomas_cobertura30m_ANO.tif (o download direto estava com a cota esgotada em 01/01/2027) e passe em
PASTA_COM_AS_COPIAS a pasta onde o Drive para computador as mostra. Depois do recorte, as cópias podem ser apagadas.
"""
import datetime, json, sys
from pathlib import Path
from osgeo import gdal

gdal.UseExceptions()
REC = Path(sys.argv[1]) / "mapbiomas"
REC.mkdir(parents=True, exist_ok=True)
COPIAS = Path(sys.argv[2])
ARQUIVOS = {1985: "117sODQAVf5S0bto55nzAeMEyvvxUzlan", 2024: "16aeW-LP4n_0OBJVEh8Vt7XI7Qbg4y7Ff"}
CAIXA = [698985, 7458592, 708485, 7466666]          # mesma caixa de trabalho dos outros recortes (EPSG:31983)

registro = []
for ano, ident in ARQUIVOS.items():
    url = f"https://drive.google.com/file/d/{ident}/view"
    origem = gdal.Open(str(COPIAS / f"temporario_mapbiomas_cobertura30m_{ano}.tif"))
    print(ano, origem.RasterXSize, "x", origem.RasterYSize, "EPSG", origem.GetSpatialRef().GetAuthorityCode(None))
    destino = REC / f"mapbiomas_{ano}.tif"
    gdal.Warp(str(destino), origem, dstSRS="EPSG:31983", outputBounds=CAIXA, xRes=30, yRes=30,
              resampleAlg="near", targetAlignedPixels=True, creationOptions=["COMPRESS=DEFLATE"])
    registro.append(dict(ano=ano, arquivo=destino.name, drive_id=ident, url=url, consulta=str(datetime.date.today())))
    print("recorte gravado:", destino.name, destino.stat().st_size, "bytes")
(REC / "consulta.json").write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
