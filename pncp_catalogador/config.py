DATA_INICIAL = "20250101"
DATA_FINAL = "20251231"

# Cada item contem o codigo exigido pela API e o nome exibido no progresso.
MODALIDADES = (
    (2, "Diálogo Competitivo"),
    (4, "Concorrência - Eletrônica"),
    (5, "Concorrência - Presencial"),
    (6, "Pregão - Eletrônico"),
    (7, "Pregão - Presencial"),
    (8, "Dispensa"),
    (9, "Inexigibilidade"),
)

PASTA_SAIDA = "saida"
ARQUIVO_CSV = "catalogo_pncp.csv"

MAX_PAGINAS = 10

TIMEOUT_SEGUNDOS = 60
MAX_TENTATIVAS_REQUISICAO = 5
INTERVALO_RETRY_SEGUNDOS = 2
INTERVALO_REQUISICOES_SEGUNDOS = 0.2
