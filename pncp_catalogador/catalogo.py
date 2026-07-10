import codecs
import csv
import os
import shutil


CAMPOS_CSV = [
    "cnpj_orgao",
    "razao_social_orgao",
    "uf_orgao",
    "municipio_orgao",
    "codigo_municipio_ibge",
    "ano_compra",
    "sequencial_compra",
    "modalidade",
    "objeto",
    "valor_estimado",
    "data_publicacao",
    "numero_controle_pncp",
    "quantidade_anexos",
    "sequencial_arquivo",
    "nome_arquivo",
    "tipo_documento",
    "url_lista_arquivos",
    "url_download_arquivo",
    "url_pagina_pncp",
]


def garantir_pasta(caminho):
    os.makedirs(caminho, exist_ok=True)


def criar_csv(caminho_csv):
    existe = os.path.exists(caminho_csv)

    if not existe:
        with open(caminho_csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
            writer.writeheader()
        return

    with open(caminho_csv, "rb") as origem:
        if origem.read(len(codecs.BOM_UTF8)) == codecs.BOM_UTF8:
            return

        origem.seek(0)
        caminho_temporario = f"{caminho_csv}.tmp"

        with open(caminho_temporario, "wb") as destino:
            destino.write(codecs.BOM_UTF8)
            shutil.copyfileobj(origem, destino)

    os.replace(caminho_temporario, caminho_csv)


def adicionar_linhas(caminho_csv, linhas):
    with open(caminho_csv, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CAMPOS_CSV)
        writer.writerows(linhas)
