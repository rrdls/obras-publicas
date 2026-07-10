import time

import requests

try:
    from .config import (
        INTERVALO_RETRY_SEGUNDOS,
        MAX_TENTATIVAS_REQUISICAO,
        TIMEOUT_SEGUNDOS,
    )
except ImportError:
    from config import INTERVALO_RETRY_SEGUNDOS, MAX_TENTATIVAS_REQUISICAO, TIMEOUT_SEGUNDOS


BASE_CONSULTA = "https://pncp.gov.br/api/consulta/v1"
BASE_ARQUIVOS = "https://pncp.gov.br/pncp-api/v1"
STATUS_HTTP_REPETIVEIS = {500, 502, 503, 504}


def calcular_intervalo_retry(tentativa, response=None):
    if response is not None:
        retry_after = response.headers.get("Retry-After")

        if retry_after and retry_after.isdigit():
            return int(retry_after)

    return INTERVALO_RETRY_SEGUNDOS * tentativa


def fazer_get(url, params=None):
    for tentativa in range(1, MAX_TENTATIVAS_REQUISICAO + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=TIMEOUT_SEGUNDOS,
            )
        except (requests.Timeout, requests.ConnectionError):
            if tentativa == MAX_TENTATIVAS_REQUISICAO:
                raise

            print(
                f"PNCP demorou para responder. Tentativa "
                f"{tentativa + 1}/{MAX_TENTATIVAS_REQUISICAO}..."
            )
            time.sleep(calcular_intervalo_retry(tentativa))
            continue

        if (
            response.status_code not in STATUS_HTTP_REPETIVEIS
            or tentativa == MAX_TENTATIVAS_REQUISICAO
        ):
            return response

        print(
            f"PNCP retornou HTTP {response.status_code}. Tentativa "
            f"{tentativa + 1}/{MAX_TENTATIVAS_REQUISICAO}..."
        )
        intervalo = calcular_intervalo_retry(tentativa, response)
        response.close()
        time.sleep(intervalo)


def buscar_contratacoes(data_inicial, data_final, pagina=1, codigo_modalidade=None, uf=None):
    url = f"{BASE_CONSULTA}/contratacoes/publicacao"

    params = {
        "dataInicial": data_inicial,
        "dataFinal": data_final,
        "pagina": pagina,
    }

    if codigo_modalidade is not None:
        params["codigoModalidadeContratacao"] = codigo_modalidade

    if uf:
        params["uf"] = uf

    response = fazer_get(url, params=params)

    if response.status_code == 204:
        return []

    response.raise_for_status()

    return response.json()


def listar_arquivos(cnpj, ano_compra, sequencial_compra):
    url = montar_url_lista_arquivos(cnpj, ano_compra, sequencial_compra)

    response = fazer_get(url)

    if response.status_code in (204, 404):
        return []

    response.raise_for_status()
    return response.json()


def montar_url_lista_arquivos(cnpj, ano_compra, sequencial_compra):
    return (
        f"{BASE_ARQUIVOS}/orgaos/{cnpj}"
        f"/compras/{ano_compra}/{sequencial_compra}/arquivos"
    )


def montar_url_download_arquivo(cnpj, ano_compra, sequencial_compra, sequencial_arquivo):
    return (
        f"{BASE_ARQUIVOS}/orgaos/{cnpj}"
        f"/compras/{ano_compra}/{sequencial_compra}"
        f"/arquivos/{sequencial_arquivo}"
    )
