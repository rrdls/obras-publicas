import codecs
import csv
import os
import tempfile
import unittest
from unittest.mock import MagicMock, call, patch

import requests

from pncp_catalogador.catalogo import CAMPOS_CSV, adicionar_linhas, criar_csv
from pncp_catalogador.config import MODALIDADES
from pncp_catalogador.main import (
    criar_parser_argumentos,
    criar_linhas_catalogo,
    executar,
    montar_nome_csv,
    normalizar_lista_arquivos,
    obter_lista_dados,
    obter_total_paginas,
    resolver_periodo,
    resolver_modalidades,
    resolver_pasta_saida,
)
from pncp_catalogador.pncp_client import buscar_contratacoes


class CatalogadorTest(unittest.TestCase):
    def test_nome_csv_inclui_ano_e_uf(self):
        self.assertEqual(
            montar_nome_csv("20250101", "20251231", "AL"),
            "catalogo_pncp_2025_AL_mod-2-4-5-6-7-8-9.csv",
        )

    def test_nome_csv_inclui_intervalo_personalizado(self):
        self.assertEqual(
            montar_nome_csv("20250301", "20250331", "AL"),
            "catalogo_pncp_20250301_20250331_AL_mod-2-4-5-6-7-8-9.csv",
        )

    def test_nome_csv_inclui_intervalo_de_anos(self):
        self.assertEqual(
            montar_nome_csv("20230101", "20251231", "AL"),
            "catalogo_pncp_2023_2025_AL_mod-2-4-5-6-7-8-9.csv",
        )

    def test_nome_csv_usa_br_sem_filtro_de_uf(self):
        self.assertEqual(
            montar_nome_csv("20250101", "20251231"),
            "catalogo_pncp_2025_BR_mod-2-4-5-6-7-8-9.csv",
        )

    def test_nome_csv_inclui_modalidades_selecionadas(self):
        modalidades = ((4, "Concorrência - Eletrônica"), (5, "Concorrência - Presencial"))

        self.assertEqual(
            montar_nome_csv("20250101", "20251231", "AL", modalidades),
            "catalogo_pncp_2025_AL_mod-4-5.csv",
        )

    @patch("pncp_catalogador.pncp_client.requests.get")
    def test_buscar_contratacoes_trata_resposta_sem_conteudo(self, requests_get):
        requests_get.return_value.status_code = 204

        resposta = buscar_contratacoes("20250101", "20251231", codigo_modalidade=2)

        self.assertEqual(resposta, [])

    @patch("pncp_catalogador.pncp_client.time.sleep")
    @patch("pncp_catalogador.pncp_client.requests.get")
    def test_buscar_contratacoes_repete_apos_timeout(self, requests_get, sleep):
        resposta_http = MagicMock(status_code=200)
        resposta_http.json.return_value = {"data": []}
        requests_get.side_effect = [requests.Timeout(), resposta_http]

        resposta = buscar_contratacoes("20250101", "20251231", codigo_modalidade=2)

        self.assertEqual(resposta, {"data": []})
        self.assertEqual(requests_get.call_count, 2)
        sleep.assert_called_once_with(2)

    @patch("pncp_catalogador.pncp_client.time.sleep")
    @patch("pncp_catalogador.pncp_client.requests.get")
    def test_buscar_contratacoes_repete_apos_erro_500(self, requests_get, sleep):
        resposta_erro = MagicMock(status_code=500, headers={})
        resposta_http = MagicMock(status_code=200, headers={})
        resposta_http.json.return_value = {"data": []}
        requests_get.side_effect = [resposta_erro, resposta_http]

        resposta = buscar_contratacoes("20240101", "20241231", codigo_modalidade=9)

        self.assertEqual(resposta, {"data": []})
        self.assertEqual(requests_get.call_count, 2)
        resposta_erro.close.assert_called_once_with()
        sleep.assert_called_once_with(2)

    def test_cli_aceita_uf_orgao(self):
        argumentos = criar_parser_argumentos().parse_args(["--uf_orgao", "al"])

        self.assertEqual(argumentos.uf_orgao, "AL")

    def test_cli_aceita_lista_de_modalidades(self):
        argumentos = criar_parser_argumentos().parse_args(["--modalidades", "4", "5", "8"])

        self.assertEqual(
            resolver_modalidades(argumentos.modalidades),
            (
                (4, "Concorrência - Eletrônica"),
                (5, "Concorrência - Presencial"),
                (8, "Dispensa"),
            ),
        )

    def test_cli_usa_modalidades_padrao_quando_lista_nao_e_informada(self):
        self.assertEqual(resolver_modalidades(None), MODALIDADES)

    def test_cli_converte_ano_em_periodo_completo(self):
        argumentos = criar_parser_argumentos().parse_args(["--ano", "2025"])

        self.assertEqual(resolver_periodo(argumentos), ("20250101", "20251231"))

    def test_cli_converte_intervalo_de_anos_em_datas_inclusivas(self):
        argumentos = criar_parser_argumentos().parse_args(
            ["--ano_inicial", "2023", "--ano_final", "2025"]
        )

        self.assertEqual(resolver_periodo(argumentos), ("20230101", "20251231"))

    def test_cli_aceita_intervalo_com_data_final_inclusiva(self):
        argumentos = criar_parser_argumentos().parse_args(
            ["--data_inicial", "20250301", "--data_final", "20250331"]
        )

        self.assertEqual(resolver_periodo(argumentos), ("20250301", "20250331"))

    def test_modalidades_de_obras_sao_tuplas_nomeadas(self):
        self.assertEqual(
            MODALIDADES,
            (
                (2, "Diálogo Competitivo"),
                (4, "Concorrência - Eletrônica"),
                (5, "Concorrência - Presencial"),
                (6, "Pregão - Eletrônico"),
                (7, "Pregão - Presencial"),
                (8, "Dispensa"),
                (9, "Inexigibilidade"),
            ),
        )

    @patch("pncp_catalogador.main.buscar_contratacoes")
    def test_executar_inicia_paginacao_para_cada_modalidade(self, buscar_contratacoes):
        buscar_contratacoes.return_value = {"data": []}
        modalidades = (
            (4, "Concorrência - Eletrônica"),
            (8, "Dispensa"),
        )

        with tempfile.TemporaryDirectory() as pasta:
            with patch("pncp_catalogador.main.resolver_pasta_saida", return_value=pasta):
                executar(
                    uf_orgao="AL",
                    data_inicial="20250301",
                    data_final="20250331",
                    modalidades=modalidades,
                )

        chamadas_esperadas = [
            call(
                data_inicial="20250301",
                data_final="20250331",
                pagina=1,
                codigo_modalidade=codigo,
                uf="AL",
            )
            for codigo, _ in modalidades
        ]
        self.assertEqual(buscar_contratacoes.call_args_list, chamadas_esperadas)

    def test_obter_lista_dados_aceita_formatos_comuns_do_endpoint(self):
        contratacoes = [{"sequencialCompra": 1}]

        self.assertEqual(obter_lista_dados(contratacoes), contratacoes)
        self.assertEqual(obter_lista_dados({"data": contratacoes}), contratacoes)
        self.assertEqual(obter_lista_dados({"content": contratacoes}), contratacoes)
        self.assertEqual(obter_lista_dados({"items": contratacoes}), contratacoes)
        self.assertEqual(obter_lista_dados(None), [])

    def test_obter_total_paginas_aceita_chaves_comuns(self):
        self.assertEqual(obter_total_paginas({"totalPaginas": 7}), 7)
        self.assertEqual(obter_total_paginas({"totalPages": 5}), 5)
        self.assertEqual(obter_total_paginas({"paginas": 3}), 3)
        self.assertEqual(obter_total_paginas([]), 1)

    def test_normalizar_lista_arquivos_aceita_formatos_comuns(self):
        arquivos = [{"sequencialDocumento": 2}]

        self.assertEqual(normalizar_lista_arquivos(arquivos), arquivos)
        self.assertEqual(normalizar_lista_arquivos({"data": arquivos}), arquivos)
        self.assertEqual(normalizar_lista_arquivos({"content": arquivos}), arquivos)
        self.assertEqual(normalizar_lista_arquivos({"items": arquivos}), arquivos)
        self.assertEqual(normalizar_lista_arquivos("invalido"), [])

    def test_criar_linhas_catalogo_gera_uma_linha_por_anexo_sem_baixar_arquivo(self):
        contratacao = {
            "orgaoEntidade": {
                "cnpj": "01409580000138",
                "razaoSocial": "Orgao X",
            },
            "unidadeOrgao": {
                "ufSigla": "CE",
                "municipioNome": "Fortaleza",
                "codigoIbge": "2304400",
            },
            "anoCompra": 2025,
            "sequencialCompra": 2002,
            "modalidadeNome": "Dispensa",
            "objetoCompra": "Contratacao Y",
            "valorTotalEstimado": 1000.5,
            "dataPublicacaoPncp": "2025-01-02",
            "numeroControlePNCP": "01409580000138-1-000002/2025",
        }
        arquivos = [
            {
                "sequencialDocumento": 10,
                "nome": "ANEXO I.pdf",
                "tipoDocumentoNome": "Edital",
            },
            {
                "sequencialArquivo": 11,
                "titulo": "Termo de referencia",
                "tipoDocumento": "Termo",
            },
        ]

        linhas = criar_linhas_catalogo(contratacao, arquivos)

        self.assertEqual(len(linhas), 2)
        self.assertEqual(linhas[0]["cnpj_orgao"], "01409580000138")
        self.assertEqual(linhas[0]["uf_orgao"], "CE")
        self.assertEqual(linhas[0]["municipio_orgao"], "Fortaleza")
        self.assertEqual(linhas[0]["codigo_municipio_ibge"], "2304400")
        self.assertEqual(linhas[0]["quantidade_anexos"], 2)
        self.assertEqual(linhas[0]["sequencial_arquivo"], 10)
        self.assertEqual(linhas[0]["nome_arquivo"], "ANEXO I.pdf")
        self.assertEqual(linhas[0]["tipo_documento"], "Edital")
        self.assertEqual(
            linhas[0]["url_lista_arquivos"],
            "https://pncp.gov.br/pncp-api/v1/orgaos/"
            "01409580000138/compras/2025/2002/arquivos",
        )
        self.assertEqual(
            linhas[0]["url_download_arquivo"],
            "https://pncp.gov.br/pncp-api/v1/orgaos/"
            "01409580000138/compras/2025/2002/arquivos/10",
        )
        self.assertEqual(
            linhas[0]["url_pagina_pncp"],
            "https://pncp.gov.br/app/editais/01409580000138-1-000002/2025",
        )
        self.assertEqual(linhas[1]["sequencial_arquivo"], 11)
        self.assertEqual(linhas[1]["nome_arquivo"], "Termo de referencia")

    def test_csv_cria_cabecalho_e_adiciona_linhas(self):
        linha = {campo: "" for campo in CAMPOS_CSV}
        linha["cnpj_orgao"] = "01409580000138"
        linha["nome_arquivo"] = "ANEXO I.pdf"

        with tempfile.TemporaryDirectory() as pasta:
            caminho_csv = os.path.join(pasta, "catalogo_pncp.csv")

            criar_csv(caminho_csv)
            adicionar_linhas(caminho_csv, [linha])

            with open(caminho_csv, "rb") as arquivo:
                self.assertEqual(arquivo.read(len(codecs.BOM_UTF8)), codecs.BOM_UTF8)

            with open(caminho_csv, newline="", encoding="utf-8-sig") as arquivo:
                registros = list(csv.DictReader(arquivo))

        self.assertEqual(len(registros), 1)
        self.assertEqual(registros[0]["cnpj_orgao"], "01409580000138")
        self.assertEqual(registros[0]["nome_arquivo"], "ANEXO I.pdf")
        self.assertEqual(list(registros[0].keys()), CAMPOS_CSV)

    def test_criar_csv_adiciona_bom_em_arquivo_utf8_existente(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho_csv = os.path.join(pasta, "catalogo_pncp.csv")

            with open(caminho_csv, "w", newline="", encoding="utf-8") as arquivo:
                arquivo.write("nome\nContratação\n")

            criar_csv(caminho_csv)

            with open(caminho_csv, "rb") as arquivo:
                conteudo = arquivo.read()

        self.assertTrue(conteudo.startswith(codecs.BOM_UTF8))
        self.assertEqual(conteudo.decode("utf-8-sig"), "nome\nContratação\n")

    def test_resolver_pasta_saida_usa_diretorio_do_pacote(self):
        self.assertTrue(resolver_pasta_saida().endswith("pncp_catalogador/saida"))


if __name__ == "__main__":
    unittest.main()
