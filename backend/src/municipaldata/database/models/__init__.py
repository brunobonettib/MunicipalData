"""Persistence model registry imported by Alembic."""

from municipaldata.database.models.file_import import (
    FileImportRecord,
    ImportErrorRecord,
    ImportRowRecord,
)
from municipaldata.database.models.financial import (
    AgencyRecord,
    AgreementRecord,
    AmendmentRecord,
    TransferRecord,
)
from municipaldata.database.models.municipality import MunicipalityRecord

__all__ = [
    "FileImportRecord",
    "AgencyRecord",
    "AgreementRecord",
    "AmendmentRecord",
    "ImportErrorRecord",
    "ImportRowRecord",
    "MunicipalityRecord",
    "TransferRecord",
]
