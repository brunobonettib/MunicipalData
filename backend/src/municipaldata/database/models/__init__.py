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
from municipaldata.database.models.security import (
    AccessRoleRecord,
    AuditEventRecord,
    UserRecord,
)

__all__ = [
    "FileImportRecord",
    "AgencyRecord",
    "AccessRoleRecord",
    "AgreementRecord",
    "AmendmentRecord",
    "AuditEventRecord",
    "ImportErrorRecord",
    "ImportRowRecord",
    "MunicipalityRecord",
    "TransferRecord",
    "UserRecord",
]
