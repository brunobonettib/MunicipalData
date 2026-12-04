# Third-party notices and data provenance

The MIT license in `LICENSE` covers the original MunicipalData source code and
the synthetic demonstration fixtures created for this repository. It does not
replace the licenses of third-party packages or relicense public reference data.

## Dependencies

Python and JavaScript dependencies retain their respective licenses. The locked
dependency set includes permissive MIT, BSD, Apache-2.0 and ISC packages, as well
as packages under MPL-2.0 and LGPL-3.0-only terms. No dependency source or binary
is vendored in this repository; package managers retrieve it from its publisher.

## IBGE municipality reference data

`backend/src/municipaldata/data/ibge_sc_municipalities.json` is a validated
snapshot of the 295 Santa Catarina municipalities obtained from the official
IBGE Localidades API. MunicipalData attributes that source and does not claim
ownership of or apply the project MIT license to the IBGE data.

- Official endpoint: <https://servicodados.ibge.gov.br/api/v1/localidades/estados/42/municipios>
- IBGE open-data portal: <https://www.ibge.gov.br/acesso-informacao/dados-abertos.html>

The financial records in `data/samples/` and the optional demonstration seed are
synthetic. They are not official municipal accounting records.
