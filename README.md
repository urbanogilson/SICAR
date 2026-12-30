# SICAR

[English](README.md) | [Português (BR)](README.pt-br.md)

This tool is designed for students, researchers, data scientists, or anyone who would like to have access to [SICAR](https://consulta.car.gov.br/geoservices) files.

## Badges

[![Open In Collab](.github/colab-badge.svg)](https://colab.research.google.com/github/urbanogilson/SICAR/blob/main/examples/colab.ipynb)
[![made-with-python](https://img.shields.io/badge/Made%20with-Python-1f425f.svg)](https://www.python.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Docker Pulls](https://img.shields.io/docker/pulls/urbanogilson/sicar)](https://hub.docker.com/r/urbanogilson/sicar)
[![Coverage Status](https://coveralls.io/repos/github/urbanogilson/SICAR/badge.svg?branch=main)](https://coveralls.io/github/urbanogilson/SICAR?branch=main)
[![interrogate](.github/interrogate_badge.svg)](https://interrogate.readthedocs.io/)

## Features

- Download a polygon for a state, a city, or the entire country
- Shapefile (zip), GeoPackage, and CSV formats
- List the cities of a state
- Get the release date of each polygon

## Installation

Requires Python 3.12+.

Install with [uv](https://docs.astral.sh/uv/) (recommended):

```bash
uv add "SICAR @ git+https://github.com/urbanogilson/SICAR"
```

Or with pip:

```bash
pip install "git+https://github.com/urbanogilson/SICAR"
```

If you don't want to install dependencies on your computer or don't know how to install them, you can use [Google Colab](#run-with-google-colab), subject to the network restriction below.

> [!IMPORTANT]
> SICAR appears to accept connections only from Brazil (observed in December 2026). From other countries, including most Google Colab, GitHub Codespaces and GitHub Actions machines, requests fail with `ConnectTimeout`. Run the package from a Brazilian network, or set the `HTTPS_PROXY` environment variable to a proxy in Brazil before creating `Sicar()`.

## Documentation

- [SICAR package - API](https://gilsonurbano.com/sicar-api/)
- [SICAR package - What is? Why?](https://gilsonurbano.com/posts/sicar/)
- [Data dictionary](#data-dictionary)

## Usage/Examples

```python
from SICAR import FileType, Polygon, Sicar, State
import pprint

# Create Sicar instance
car = Sicar()

# Get the release date of each polygon
pprint.pprint(car.get_release_dates())
# {<Polygon.AREA_PROPERTY: 'AREA_IMOVEL'>: '01/12/2026',
#  <Polygon.APPS: 'APPS'>: '01/12/2026',
#  ...
#  <Polygon.LEGAL_RESERVE: 'RESERVA_LEGAL'>: '01/12/2026'}

# Download the APPS polygon for the PA state (zipped shapefile by default)
car.download_state(State.PA, Polygon.APPS)

# Same data as a GeoPackage, or as a CSV
car.download_state(State.PA, Polygon.APPS, file_type=FileType.GPKG)
car.download_state("PA", "APPS", file_type="csv")

# List the cities of a state (name -> IBGE code)
pprint.pprint(car.get_cities(State.AP))
# {'Amapá': 1600105, 'Calçoene': 1600204, ..., 'Macapá': 1600303, ...}

# Download a city by name (accents and case are ignored) or by IBGE code
car.download_city(State.AP, "macapa", Polygon.LEGAL_RESERVE)
car.download_city(State.AP, 1600303, Polygon.LEGAL_RESERVE, file_type=FileType.CSV)

# Download a polygon for every state
car.download_country(Polygon.LEGAL_RESERVE, folder="brazil")
```

### File formats

| `FileType` | File | State | City | Notes |
|------------|------|:-----:|:----:|-------|
| `SHAPEFILE` | `.zip` | ✅ (default) | ❌ | ESRI shapefile |
| `GPKG` | `.gpkg` | ✅ | ✅ (default) | OGC GeoPackage |
| `CSV` | `.csv` | ✅ | ✅ | Attributes only, no geometry. Semicolon-separated, decimal comma |

Files are saved as `<UF>_<POLYGON>.<ext>` for states and `<UF>_<City>_<POLYGON>.<ext>` for cities. If SICAR has no data for the request (for example, a city without a given polygon), the download methods return `None` and log a warning.

Set `logging.basicConfig(level=logging.DEBUG)` to see each download attempt.

### Download options

All download methods (`download_state`, `download_city`, `download_country`) also accept:

- `overwrite=False`: keep files that are already complete instead of downloading them again. Use it to resume an interrupted `download_country` run.
- `progress=False`: hide the progress bars (useful in logs and CI).

```python
# Resume a country download, without progress bars
car.download_country(
    Polygon.LEGAL_RESERVE, folder="brazil", overwrite=False, progress=False
)
```

### Run with Google Colab

Using Google Colab, you don't need to install the dependencies on your computer and you can save files directly to your Google Drive. Colab machines are usually outside Brazil, so you may need a proxy: see the note in [Installation](#installation).

[![Open In Collab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/urbanogilson/SICAR/blob/main/examples/colab.ipynb)

### Run with Docker

Pull Image from Docker Hub [urbanogilson/sicar](https://hub.docker.com/r/urbanogilson/sicar)

```sh
docker pull urbanogilson/sicar:latest
```

Run the downloaded Docker Image using an entry point (file) from your machine (host)

```sh
docker run -i -v $(pwd):/sicar urbanogilson/sicar:latest -<./examples/docker.py
```

Note: Update the entry point file [./examples/docker.py](./examples/docker.py) or create a new one to download data based on your needs.

or pass a script through `STDIN`

```sh
docker run -i -v $(pwd):/sicar urbanogilson/sicar:latest -<<EOF
from SICAR import Sicar, State, Polygon

car = Sicar()

car.download_state(state='MG', polygon=Polygon.CONSOLIDATED_AREA, folder='MG')
EOF
```

Note: Using `$(pwd)` the container will save the download data into the current folder.

Optional: Make an external directory to store the downloaded data and use a volume parameter in the run command to point to it.

## Data dictionary

> Based on the official [SICAR Data Dictionary](docs/Dicionario_de_Dados_SICAR.pdf).

| **Attribute** | **Classification** | **Data type** | **Description** |
|---------------|--------------------|---------------|-----------------|
| cod_tema      | public | text   | Indicates the code of the land use theme that makes up the registration of the rural property or possession in the National Rural Environmental Registry System (Sicar). This data classifies the different areas of the property according to their characteristics and regulations. |
| nom_tema      | public | text   | Indicates the name of the theme or environmental land use category that makes up the registration of the rural property or possession in the Sicar. This data classifies the different areas of the property according to their characteristics and regulations, including, for example: Permanent Preservation Area (APP), Remnant of Native Vegetation, Legal Reserve, Restricted Use Area, Consolidated Rural Area, Administrative Easement, Path, Hydrography, Wetland, Areas with Altitude Higher than 1800 meters, Areas with Slopes Higher than 45 degrees, Hilltops, Plateau Edges, Fallow Area, Mangrove and Restinga. |
| cod_imovel    | public | text   | Unique registration number assigned to each rural property or possession in the Sicar at the moment of its registration. |
| mod_fiscal    | public | number | Agrarian unit of measurement that varies by municipality and is used to classify the size of a rural property or possession (small, medium, large) in the Sicar, according to current legislation. |
| num_area      | public | number | Total gross area of the rural property informed by the owner or possessor at the moment of registration in the Sicar. |
| ind_status    | public | text   | Status of the registration in CAR, according to Normative Instruction no. 2, of May 6, 2014, of the Ministry of the Environment (https://www.car.gov.br/leis/IN_CAR.pdf), and the Resolution No. 3, of August 27, 2018, of the Brazilian Forest Service (https://imprensanacional.gov.br/materia/-/asset_publisher/Kujrw0TZC2Mb/content/id/38537086/do1-2018-08-28-resolucao-n-3-de-27-de-agos-de-2018-38536774), being AT - Active; PE - Pending; SU - Suspended; and CA - Cancelled. |
| ind_tipo      | public | text   | Classification of the type of rural property or possession according to the registration in the Sicar. Being IRU - Rural Property; AST - Agrarian Reform Settlements; PCT - Traditional Peoples and Communities. |
| des_condic    | public | text   | Indicates the current condition of the rural property or possession registration analysis in the Sicar. Reflects the stage the registration is at in the validation process, according to the progress of the technical analysis by the competent body. |
| municipio     | public | text   | Indicates the municipal political-administrative unit to which the rural property or possession is territorially located. |
| cod_estado    | public | text   | Two-letter code (UF) that identifies the Federative Unit (state) of Brazil to which the rural property or possession is located. |
| dat_criaca    | public | text   | Date on which the rural property or possession was registered in the Sicar. |
| dat_atuali    | public | text   | Date of the last time the registration data of the rural property or possession was modified in the Sicar. |

## Acknowledgements

- [Sicar - Sistema Nacional de Cadastro Ambiental Rural](https://www.car.gov.br/)
- [Sicar - Base de Downloads](https://consulta.car.gov.br/geoservices)

## Roadmap

- [ ] Upload to pypi registry

## Contributing

This project uses [uv](https://docs.astral.sh/uv/) for dependency management. Set up the environment:

```bash
git clone https://github.com/urbanogilson/SICAR && cd SICAR
uv sync --all-extras
pre-commit install
```

Run the checks and tests:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run interrogate src
uv run coverage run --rcfile=pyproject.toml -m unittest tests/unit/*.py
```

Integration tests download real data from SICAR, so they are slow (about 10 minutes). CI runs them weekly; to test a pull request, run the *Integration tests* workflow on its branch (Actions tab, or `gh workflow run integration.yml --ref <branch>`). To run them locally:

```bash
uv run python -m unittest tests/integration/*.py
```

To try your local changes from outside the project environment, install the package as editable. `--with .` can reuse a stale cached build of the package and run old code:

```bash
uv run --isolated --no-project --with-editable . python -c "from SICAR import Sicar; print(Sicar().get_release_dates())"
```

Alternatively, a fully configured development environment is available using [Visual Studio Code Dev Containers](https://code.visualstudio.com/docs/remote/containers).

[![Open in Remote - Containers](https://img.shields.io/static/v1?label=Remote%20-%20Containers&message=Open&color=blue&logo=visualstudiocode)](https://vscode.dev/redirect?url=vscode://ms-vscode-remote.remote-containers/cloneInVolume?url=https://github.com/urbanogilson/SICAR)

Contributions are always welcome!

## Feedback

If you have any feedback, please reach me at hello@gilsonurbano.com

## License

[MIT](LICENSE)
