import argparse
import os
import time
from datetime import datetime

try:
    from .catalogo import adicionar_linhas, criar_csv, garantir_pasta
    from .config import (
        ARQUIVO_CSV,
        DATA_FINAL,
        DATA_INICIAL,
        INTERVALO_REQUISICOES_SEGUNDOS,
        MAX_PAGINAS,
        MODALIDADES,
        PASTA_SAIDA,
    )
    from .pncp_client import (
        buscar_contratacoes,
        listar_arquivos,
        montar_url_download_arquivo,
        montar_url_lista_arquivos,
    )
except ImportError:
    from catalogo import adicionar_linhas, criar_csv, garantir_pasta
    from config import (
        ARQUIVO_CSV,
        DATA_FINAL,
        DATA_INICIAL,
        INTERVALO_REQUISICOES_SEGUNDOS,
        MAX_PAGINAS,
        MODALIDADES,
        PASTA_SAIDA,
    )
    from pncp_client import (
        buscar_contratacoes,
        listar_arquivos,
        montar_url_download_arquivo,
        montar_url_lista_arquivos,
    )


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def validar_ano(valor):
    if len(valor) != 4 or not valor.isdigit():
        raise argparse.ArgumentTypeError("o ano deve ter quatro digitos, por exemplo: 2025")

    return valor


def validar_data(valor):
    try:
        datetime.strptime(valor, "%Y%m%d")
    except ValueError as erro:
        raise argparse.ArgumentTypeError(
            "a data deve estar no formato AAAAMMDD, por exemplo: 20250101"
        ) from erro

    return valor


def criar_parser_argumentos():
    parser = argparse.ArgumentParser(description="Cataloga contratacoes e anexos do PNCP.")
    parser.add_argument(
        "--uf_orgao",
        "--uf-orgao",
        dest="uf_orgao",
        type=str.upper,
        help="Filtra pela UF da unidade contratante, por exemplo: AL",
    )
    parser.add_argument(
        "--ano",
        type=validar_ano,
        help="Consulta o ano completo, de 1 de janeiro a 31 de dezembro",
    )
    parser.add_argument(
        "--ano_inicial",
        "--ano-inicial",
        dest="ano_inicial",
        type=validar_ano,
        help="Primeiro ano do intervalo",
    )
    parser.add_argument(
        "--ano_final",
        "--ano-final",
        dest="ano_final",
        type=validar_ano,
        help="Ultimo ano do intervalo, inclusive",
    )
    parser.add_argument(
        "--data_inicial",
        "--data-inicial",
        dest="data_inicial",
        type=validar_data,
        help="Data inicial no formato AAAAMMDD",
    )
    parser.add_argument(
        "--data_final",
        "--data-final",
        dest="data_final",
        type=validar_data,
        help="Data final inclusiva no formato AAAAMMDD",
    )
    parser.add_argument(
        "--modalidades",
        nargs="+",
        type=int,
        metavar="CODIGO",
        help="Codigos das modalidades; padrao: 2 4 5 6 7 8 9",
    )
    return parser


def resolver_periodo(argumentos):
    informou_datas = argumentos.data_inicial or argumentos.data_final
    informou_intervalo_anos = argumentos.ano_inicial or argumentos.ano_final

    if argumentos.ano and (informou_intervalo_anos or informou_datas):
        raise ValueError("use apenas uma forma de informar o periodo")

    if informou_intervalo_anos and informou_datas:
        raise ValueError("use anos ou datas completas, nao os dois")

    if bool(argumentos.ano_inicial) != bool(argumentos.ano_final):
        raise ValueError("--ano_inicial e --ano_final devem ser informados juntos")

    if bool(argumentos.data_inicial) != bool(argumentos.data_final):
        raise ValueError("--data_inicial e --data_final devem ser informadas juntas")

    if argumentos.ano:
        return f"{argumentos.ano}0101", f"{argumentos.ano}1231"

    if argumentos.ano_inicial:
        if argumentos.ano_inicial > argumentos.ano_final:
            raise ValueError("o ano inicial nao pode ser posterior ao ano final")

        return f"{argumentos.ano_inicial}0101", f"{argumentos.ano_final}1231"

    if argumentos.data_inicial:
        if argumentos.data_inicial > argumentos.data_final:
            raise ValueError("a data inicial nao pode ser posterior a data final")

        return argumentos.data_inicial, argumentos.data_final

    return DATA_INICIAL, DATA_FINAL


def resolver_modalidades(codigos):
    if not codigos:
        return MODALIDADES

    modalidades_disponiveis = dict(MODALIDADES)
    codigos_unicos = tuple(dict.fromkeys(codigos))
    codigos_invalidos = [
        codigo for codigo in codigos_unicos if codigo not in modalidades_disponiveis
    ]

    if codigos_invalidos:
        disponiveis = ", ".join(str(codigo) for codigo in modalidades_disponiveis)
        invalidos = ", ".join(str(codigo) for codigo in codigos_invalidos)
        raise ValueError(
            f"modalidades invalidas: {invalidos}; codigos disponiveis: {disponiveis}"
        )

    return tuple((codigo, modalidades_disponiveis[codigo]) for codigo in codigos_unicos)


def resolver_pasta_saida():
    if os.path.isabs(PASTA_SAIDA):
        return PASTA_SAIDA

    return os.path.join(BASE_DIR, PASTA_SAIDA)


def montar_nome_csv(data_inicial, data_final, uf_orgao=None, modalidades=MODALIDADES):
    nome_base, extensao = os.path.splitext(ARQUIVO_CSV)

    if data_inicial.endswith("0101") and data_final.endswith("1231"):
        ano_inicial = data_inicial[:4]
        ano_final = data_final[:4]
        periodo = ano_inicial if ano_inicial == ano_final else f"{ano_inicial}_{ano_final}"
    else:
        periodo = f"{data_inicial}_{data_final}"

    localidade = uf_orgao.upper() if uf_orgao else "BR"
    codigos_modalidades = "-".join(str(codigo) for codigo, _ in modalidades)
    return f"{nome_base}_{periodo}_{localidade}_mod-{codigos_modalidades}{extensao}"


def obter_lista_dados(resposta):
    if isinstance(resposta, list):
        return resposta

    if isinstance(resposta, dict):
        return resposta.get("data") or resposta.get("content") or resposta.get("items") or []

    return []


def obter_total_paginas(resposta):
    if not isinstance(resposta, dict):
        return 1

    return resposta.get("totalPaginas") or resposta.get("totalPages") or resposta.get("paginas") or 1


def normalizar_lista_arquivos(resposta_arquivos):
    if isinstance(resposta_arquivos, list):
        return resposta_arquivos

    if isinstance(resposta_arquivos, dict):
        return (
            resposta_arquivos.get("data")
            or resposta_arquivos.get("content")
            or resposta_arquivos.get("items")
            or []
        )

    return []


def pegar_orgao(contratacao):
    return contratacao.get("orgaoEntidade") or {}


def pegar_cnpj(contratacao):
    return pegar_orgao(contratacao).get("cnpj")


def pegar_razao_social(contratacao):
    return pegar_orgao(contratacao).get("razaoSocial")


def pegar_sequencial_arquivo(arquivo, indice):
    return (
        arquivo.get("sequencialDocumento")
        or arquivo.get("sequencialArquivo")
        or arquivo.get("sequencial")
        or arquivo.get("id")
        or indice
    )


def pegar_nome_arquivo(arquivo):
    return (
        arquivo.get("nome")
        or arquivo.get("titulo")
        or arquivo.get("nomeArquivo")
        or arquivo.get("tipoDocumentoNome")
        or arquivo.get("descricao")
        or ""
    )


def pegar_tipo_documento(arquivo):
    return arquivo.get("tipoDocumentoNome") or arquivo.get("tipoDocumento") or arquivo.get("tipo") or ""


def montar_url_pagina_pncp(contratacao):
    numero_controle = contratacao.get("numeroControlePNCP")

    if numero_controle:
        return f"https://pncp.gov.br/app/editais/{numero_controle}"

    return ""


def criar_linhas_catalogo(contratacao, arquivos):
    cnpj = pegar_cnpj(contratacao)
    razao_social = pegar_razao_social(contratacao)
    unidade_orgao = contratacao.get("unidadeOrgao") or {}
    ano_compra = contratacao.get("anoCompra")
    sequencial_compra = contratacao.get("sequencialCompra")
    quantidade_anexos = len(arquivos)

    url_lista_arquivos = montar_url_lista_arquivos(
        cnpj,
        ano_compra,
        sequencial_compra,
    )

    linhas = []

    for indice, arquivo in enumerate(arquivos, start=1):
        sequencial_arquivo = pegar_sequencial_arquivo(arquivo, indice)

        linhas.append(
            {
                "cnpj_orgao": cnpj,
                "razao_social_orgao": razao_social,
                "uf_orgao": unidade_orgao.get("ufSigla"),
                "municipio_orgao": unidade_orgao.get("municipioNome"),
                "codigo_municipio_ibge": unidade_orgao.get("codigoIbge"),
                "ano_compra": ano_compra,
                "sequencial_compra": sequencial_compra,
                "modalidade": contratacao.get("modalidadeNome"),
                "objeto": contratacao.get("objetoCompra"),
                "valor_estimado": contratacao.get("valorTotalEstimado"),
                "data_publicacao": contratacao.get("dataPublicacaoPncp"),
                "numero_controle_pncp": contratacao.get("numeroControlePNCP"),
                "quantidade_anexos": quantidade_anexos,
                "sequencial_arquivo": sequencial_arquivo,
                "nome_arquivo": pegar_nome_arquivo(arquivo),
                "tipo_documento": pegar_tipo_documento(arquivo),
                "url_lista_arquivos": url_lista_arquivos,
                "url_download_arquivo": montar_url_download_arquivo(
                    cnpj,
                    ano_compra,
                    sequencial_compra,
                    sequencial_arquivo,
                ),
                "url_pagina_pncp": montar_url_pagina_pncp(contratacao),
            }
        )

    return linhas


def executar(
    uf_orgao=None,
    data_inicial=DATA_INICIAL,
    data_final=DATA_FINAL,
    modalidades=MODALIDADES,
):
    pasta_saida = resolver_pasta_saida()
    garantir_pasta(pasta_saida)

    nome_csv = montar_nome_csv(data_inicial, data_final, uf_orgao, modalidades)
    caminho_csv = os.path.join(pasta_saida, nome_csv)
    criar_csv(caminho_csv)

    for codigo_modalidade, nome_modalidade in modalidades:
        pagina = 1

        while True:
            print(
                f"Buscando modalidade {codigo_modalidade} - {nome_modalidade}, "
                f"pagina {pagina}..."
            )

            resposta = buscar_contratacoes(
                data_inicial=data_inicial,
                data_final=data_final,
                pagina=pagina,
                codigo_modalidade=codigo_modalidade,
                uf=uf_orgao,
            )

            contratacoes = obter_lista_dados(resposta)

            if not contratacoes:
                print(f"Nenhuma contratacao encontrada para {nome_modalidade}.")
                break

            for contratacao in contratacoes:
                cnpj = pegar_cnpj(contratacao)
                ano_compra = contratacao.get("anoCompra")
                sequencial_compra = contratacao.get("sequencialCompra")

                if not cnpj or not ano_compra or not sequencial_compra:
                    continue

                try:
                    resposta_arquivos = listar_arquivos(
                        cnpj,
                        ano_compra,
                        sequencial_compra,
                    )
                except Exception as erro:
                    print(f"Erro ao listar arquivos: {erro}")
                    continue

                arquivos = normalizar_lista_arquivos(resposta_arquivos)

                if not arquivos:
                    continue

                linhas = criar_linhas_catalogo(contratacao, arquivos)
                adicionar_linhas(caminho_csv, linhas)

                unidade_orgao = contratacao.get("unidadeOrgao") or {}
                uf_contratacao = unidade_orgao.get("ufSigla") or "UF nao informada"

                print(
                    f"Catalogado: [{uf_contratacao}] {ano_compra}/{sequencial_compra} "
                    f"- {len(arquivos)} anexos"
                )

                time.sleep(INTERVALO_REQUISICOES_SEGUNDOS)

            total_paginas = obter_total_paginas(resposta)

            if pagina >= total_paginas:
                break

            if MAX_PAGINAS and pagina >= MAX_PAGINAS:
                break

            pagina += 1

    print(f"Catalogo salvo em: {caminho_csv}")


if __name__ == "__main__":
    parser = criar_parser_argumentos()
    argumentos = parser.parse_args()

    try:
        data_inicial, data_final = resolver_periodo(argumentos)
        modalidades = resolver_modalidades(argumentos.modalidades)
    except ValueError as erro:
        parser.error(str(erro))

    executar(
        uf_orgao=argumentos.uf_orgao,
        data_inicial=data_inicial,
        data_final=data_final,
        modalidades=modalidades,
    )
