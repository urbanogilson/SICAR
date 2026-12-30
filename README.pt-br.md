# SICAR

[English](README.md) | [Português (BR)](README.pt-br.md)

Esta ferramenta foi desenvolvida para estudantes, pesquisadores, cientistas de dados ou qualquer pessoa que queira ter acesso aos arquivos do [SICAR](https://consulta.car.gov.br/geoservices).

## Badges

[![Open In Collab](.github/colab-badge.svg)](https://colab.research.google.com/github/urbanogilson/SICAR/blob/main/examples/colab.ipynb)
[![made-with-python](https://img.shields.io/badge/Made%20with-Python-1f425f.svg)](https://www.python.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Docker Pulls](https://img.shields.io/docker/pulls/urbanogilson/sicar)](https://hub.docker.com/r/urbanogilson/sicar)
[![Coverage Status](https://coveralls.io/repos/github/urbanogilson/SICAR/badge.svg?branch=main)](https://coveralls.io/github/urbanogilson/SICAR?branch=main)
[![interrogate](.github/interrogate_badge.svg)](https://interrogate.readthedocs.io/)

## Funcionalidades

- Download de polígono por estado, município ou do país inteiro
- Formatos Shapefile (zip), GeoPackage e CSV
- Lista dos municípios de um estado
- Data de disponibilização de cada polígono

## Instalação

Requer Python 3.12+.

Instale com [uv](https://docs.astral.sh/uv/) (recomendado):

```bash
uv add "SICAR @ git+https://github.com/urbanogilson/SICAR"
```

Ou com pip:

```bash
pip install "git+https://github.com/urbanogilson/SICAR"
```

Se você não quiser instalar as dependências no seu computador ou não souber como instalá-las, você pode usar o [Google Colab](#executar-com-google-colab), sujeito à restrição de rede abaixo.

> [!IMPORTANT]
> O SICAR aparentemente só aceita conexões a partir do Brasil (observado em dezembro de 2026). A partir de outros países, incluindo a maioria das máquinas do Google Colab, GitHub Codespaces e GitHub Actions, as requisições falham com `ConnectTimeout`. Execute o pacote a partir de uma rede brasileira ou defina a variável de ambiente `HTTPS_PROXY` com um proxy no Brasil antes de criar `Sicar()`.

## Documentação

- [Pacote SICAR - API](https://gilsonurbano.com/sicar-api/)
- [Pacote SICAR - O que é? Por quê?](https://gilsonurbano.com/posts/sicar/)
- [Dicionário de dados](#dicionário-de-dados)

## Uso/Exemplos

```python
from SICAR import FileType, Polygon, Sicar, State
import pprint

# Cria a instância do Sicar
car = Sicar()

# Obtém a data de disponibilização de cada polígono
pprint.pprint(car.get_release_dates())
# {<Polygon.AREA_PROPERTY: 'AREA_IMOVEL'>: '01/12/2026',
#  <Polygon.APPS: 'APPS'>: '01/12/2026',
#  ...
#  <Polygon.LEGAL_RESERVE: 'RESERVA_LEGAL'>: '01/12/2026'}

# Faz o download do polígono APPS para o estado do PA (shapefile zipado por padrão)
car.download_state(State.PA, Polygon.APPS)

# Os mesmos dados em GeoPackage ou em CSV
car.download_state(State.PA, Polygon.APPS, file_type=FileType.GPKG)
car.download_state("PA", "APPS", file_type="csv")

# Lista os municípios de um estado (nome -> código IBGE)
pprint.pprint(car.get_cities(State.AP))
# {'Amapá': 1600105, 'Calçoene': 1600204, ..., 'Macapá': 1600303, ...}

# Faz o download de um município pelo nome (acentos e maiúsculas são ignorados) ou pelo código IBGE
car.download_city(State.AP, "macapa", Polygon.LEGAL_RESERVE)
car.download_city(State.AP, 1600303, Polygon.LEGAL_RESERVE, file_type=FileType.CSV)

# Faz o download de um polígono para todos os estados
car.download_country(Polygon.LEGAL_RESERVE, folder="brasil")
```

### Formatos de arquivo

| `FileType` | Arquivo | Estado | Município | Observações |
|------------|---------|:------:|:---------:|-------------|
| `SHAPEFILE` | `.zip` | ✅ (padrão) | ❌ | Shapefile ESRI |
| `GPKG` | `.gpkg` | ✅ | ✅ (padrão) | GeoPackage OGC |
| `CSV` | `.csv` | ✅ | ✅ | Somente atributos, sem geometria. Separado por ponto e vírgula, com vírgula decimal |

Os arquivos são salvos como `<UF>_<POLIGONO>.<ext>` para estados e `<UF>_<Municipio>_<POLIGONO>.<ext>` para municípios. Se o SICAR não tiver dados para a requisição (por exemplo, um município sem determinado polígono), os métodos de download retornam `None` e registram um aviso no log.

Use `logging.basicConfig(level=logging.DEBUG)` para ver cada tentativa de download.

### Opções de download

Todos os métodos de download (`download_state`, `download_city`, `download_country`) também aceitam:

- `overwrite=False`: mantém os arquivos que já estão completos em vez de baixá-los novamente. Use para retomar um `download_country` interrompido.
- `progress=False`: oculta as barras de progresso (útil em logs e CI).

```python
# Retoma o download do país, sem barras de progresso
car.download_country(
    Polygon.LEGAL_RESERVE, folder="brasil", overwrite=False, progress=False
)
```

### Executar com Google Colab

Usando o Google Colab, você não precisa instalar as dependências no seu computador e pode salvar os arquivos diretamente no seu Google Drive. As máquinas do Colab geralmente ficam fora do Brasil, então pode ser necessário um proxy: veja a nota em [Instalação](#instalação).

[![Open In Collab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/urbanogilson/SICAR/blob/main/examples/colab.ipynb)

### Executar com Docker

Baixe a imagem do Docker Hub [urbanogilson/sicar](https://hub.docker.com/r/urbanogilson/sicar)

```sh
docker pull urbanogilson/sicar:latest
```

Execute a imagem Docker baixada usando um ponto de entrada (arquivo) da sua máquina (host)

```sh
docker run -i -v $(pwd):/sicar urbanogilson/sicar:latest -<./examples/docker.py
```

Nota: Atualize o arquivo de ponto de entrada [./examples/docker.py](./examples/docker.py) ou crie um novo para fazer o download dos dados conforme suas necessidades.

ou passe um script através do `STDIN`

```sh
docker run -i -v $(pwd):/sicar urbanogilson/sicar:latest -<<EOF
from SICAR import Sicar, State, Polygon

car = Sicar()

car.download_state(state='MG', polygon=Polygon.CONSOLIDATED_AREA, folder='MG')
EOF
```

Nota: Usando `$(pwd)` o contêiner salvará os dados baixados na pasta atual.

Opcional: Crie um diretório externo para armazenar os dados baixados e use o parâmetro de volume no comando run para apontar para ele.

## Dicionário de dados

> Baseado no [Dicionário de Dados do SICAR](docs/Dicionario_de_Dados_SICAR.pdf) oficial.

| **Nome Atributo** | **Tipificação** | **Tipo de Dado** | **Descrição** |
|-------------------|-----------------|------------------|---------------|
| cod_tema      | publico | texto  | Indica o código do tema de uso do solo que compõe o cadastro da propriedade ou posse rural no Sistema Nacional de Cadastro Ambiental Rural (Sicar). Este dado classifica as diferentes áreas da propriedade conforme suas características e regulamentações. |
| nom_tema      | publico | texto  | Indica o nome do tema ou categoria ambiental de uso do solo que compõe o cadastro da propriedade ou posse rural no Sistema Nacional de Cadastro Ambiental Rural (Sicar). Este dado classifica as diferentes áreas da propriedade conforme suas características e regulamentações, incluindo, por exemplo: Área de Preservação Permanente (APP), Remanescente de Vegetação Nativa, Reserva Legal, Área de Uso Restrito, Área Rural Consolidada, Servidão Administrativa, Vereda, Hidrografia, Banhado, Áreas com Altitude Superior a 1800 metros, Áreas com Declividades Superiores a 45 graus, Topos de Morro, Bordas de Chapada, Área de Pousio, Manguezal e Restinga. |
| cod_imovel    | publico | texto  | Número de inscrição único atribuído a cada propriedade ou posse rural no Sistema Nacional de Cadastro Ambiental Rural (Sicar) no momento de sua inscrição. |
| mod_fiscal    | publico | numero | Unidade de medida agrária que varia por município e é utilizada para classificar o tamanho de uma propriedade ou posse rural (pequena, média, grande) no Sistema Nacional de Cadastro Ambiental Rural (Sicar), conforme a legislação vigente. |
| num_area      | publico | numero | Área bruta total do imóvel rural informada pelo proprietário ou possuidor no momento da inscrição no Sistema Nacional de Cadastro Ambiental Rural (Sicar). |
| ind_status    | publico | texto  | Situação do cadastro no CAR, segundo a Instrução Normativa nº 2, de 06 de maio de 2014, do Ministério do Meio Ambiente (https://www.car.gov.br/leis/IN_CAR.pdf), e a Resolução nº 3, de 27 de agosto de 2018, do Serviço Florestal Brasileiro (https://imprensanacional.gov.br/materia/-/asset_publisher/Kujrw0TZC2Mb/content/id/38537086/do1-2018-08-28-resolucao-n-3-de-27-de-agosto-de-2018-38536774), sendo AT - Ativo; PE - Pendente; SU - Suspenso; e CA - Cancelado. |
| ind_tipo      | publico | texto  | Classificação do tipo de propriedade ou posse rural conforme o registro no Sistema Nacional de Cadastro Ambiental Rural (Sicar). Sendo IRU - Imóvel Rural; AST - Assentamentos de Reforma Agrária; PCT - Povos e Comunidades Tradicionais. |
| des_condic    | publico | texto  | Indica a condição atual da análise do registro da propriedade ou posse rural no Sistema Nacional de Cadastro Ambiental Rural (Sicar). Reflete a etapa em que o cadastro se encontra no processo de validação, conforme o andamento da análise técnica pelo órgão competente. |
| municipio     | publico | texto  | Indica a unidade político-administrativa municipal à qual a propriedade ou posse rural está territorialmente localizada. |
| cod_estado    | publico | texto  | Código de duas letras (UF) que identifica a Unidade Federativa (estado) do Brasil à qual a propriedade ou posse rural está localizada. |
| dat_criaca    | publico | texto  | Data em que a propriedade ou posse rural foi inscrita no Sistema Nacional de Cadastro Ambiental Rural (Sicar). |
| dat_atuali    | publico | texto  | Data da última vez em que os dados de inscrição da propriedade ou posse rural foram modificados no Sistema Nacional de Cadastro Ambiental Rural (Sicar). |

## Agradecimentos

- [Sicar - Sistema Nacional de Cadastro Ambiental Rural](https://www.car.gov.br/)
- [Sicar - Base de Downloads](https://consulta.car.gov.br/geoservices)

## Roadmap

- [ ] Publicar no registro pypi

## Contribuindo

Este projeto usa [uv](https://docs.astral.sh/uv/) para gerenciamento de dependências. Configure o ambiente:

```bash
git clone https://github.com/urbanogilson/SICAR && cd SICAR
uv sync --all-extras
pre-commit install
```

Rode as verificações e os testes:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run interrogate src
uv run coverage run --rcfile=pyproject.toml -m unittest tests/unit/*.py
```

Os testes de integração baixam dados reais do SICAR e por isso são lentos (cerca de 10 minutos). A CI os executa semanalmente; para testar um pull request, execute o workflow *Integration tests* na branch dele (aba Actions, ou `gh workflow run integration.yml --ref <branch>`). Para executá-los localmente:

```bash
uv run python -m unittest tests/integration/*.py
```

Para testar suas alterações locais fora do ambiente do projeto, instale o pacote como editável. `--with .` pode reutilizar uma build antiga do pacote em cache e executar código desatualizado:

```bash
uv run --isolated --no-project --with-editable . python -c "from SICAR import Sicar; print(Sicar().get_release_dates())"
```

Como alternativa, um ambiente de desenvolvimento totalmente configurado está disponível usando [Visual Studio Code Dev Containers](https://code.visualstudio.com/docs/remote/containers).

[![Open in Remote - Containers](https://img.shields.io/static/v1?label=Remote%20-%20Containers&message=Open&color=blue&logo=visualstudiocode)](https://vscode.dev/redirect?url=vscode://ms-vscode-remote.remote-containers/cloneInVolume?url=https://github.com/urbanogilson/SICAR)

Contribuições são sempre bem-vindas!

## Feedback

Se você tiver algum feedback, entre em contato comigo pelo e-mail hello@gilsonurbano.com

## Licença

[MIT](LICENSE)
