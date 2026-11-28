"""Create an idempotent, deterministic synthetic financial demonstration."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from municipaldata.database.models.financial import (
    AgencyRecord,
    AgreementRecord,
    AmendmentRecord,
    TransferRecord,
    utc_now,
)
from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.session import SessionLocal

AGENCIES = (
    ("DEMO-ADM", "Agência Demonstrativa de Gestão", "ADG"),
    ("DEMO-INFRA", "Agência Demonstrativa de Infraestrutura", "ADI"),
    ("DEMO-SAUDE", "Agência Demonstrativa de Saúde", "ADS"),
    ("DEMO-EDU", "Agência Demonstrativa de Educação", "ADE"),
    ("DEMO-DESENV", "Agência Demonstrativa de Desenvolvimento", "ADD"),
)
MUNICIPALITIES = (
    "4205407",
    "4209102",
    "4202404",
    "4204202",
    "4208203",
    "4204608",
    "4216602",
    "4209300",
)
STATUSES = ("ACTIVE", "ACTIVE", "COMPLETED", "PLANNED", "SUSPENDED")


def stable_id(kind: str, key: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"municipaldata:demo:{kind}:{key}")


def seed_demo(session: Session) -> dict[str, int]:
    """Upsert a coherent portfolio dataset without duplicating a rerun."""
    municipalities = {
        record.ibge_code: record
        for record in session.scalars(
            select(MunicipalityRecord).where(
                MunicipalityRecord.ibge_code.in_(MUNICIPALITIES)
            )
        )
    }
    missing = set(MUNICIPALITIES) - set(municipalities)
    if missing:
        joined = ", ".join(sorted(missing))
        raise RuntimeError(
            f"Municipality reference data is missing: {joined}. Run the IBGE import."
        )

    agencies: list[AgencyRecord] = []
    for code, name, acronym in AGENCIES:
        record = session.scalar(select(AgencyRecord).where(AgencyRecord.code == code))
        if record is None:
            record = AgencyRecord(
                id=stable_id("agency", code),
                code=code,
                name=name,
                acronym=acronym,
                active=True,
                synthetic=True,
            )
            session.add(record)
        else:
            record.name = name
            record.acronym = acronym
            record.active = True
            record.synthetic = True
            record.updated_at = utc_now()
        agencies.append(record)
    session.flush()

    for index in range(20):
        number = f"DEMO-CONV-{index + 1:03d}"
        agency = agencies[index % len(agencies)]
        municipality = municipalities[MUNICIPALITIES[index % len(MUNICIPALITIES)]]
        agreed = Decimal(250_000 + index * 87_500).quantize(Decimal("0.01"))
        start = date(2025 + index // 12, (index % 12) + 1, 1)
        end = start + timedelta(days=540)
        agreement = session.get(AgreementRecord, stable_id("agreement", number))
        values = {
            "municipality_id": municipality.id,
            "agency_id": agency.id,
            "external_id": f"DEMO-EXT-{index + 1:03d}",
            "agreement_number": number,
            "description": (
                "[DADO SINTÉTICO] Iniciativa demonstrativa de modernização e "
                f"qualidade de dados {index + 1:02d}"
            ),
            "status": STATUSES[index % len(STATUSES)],
            "planned_amount": agreed * Decimal("1.15"),
            "agreed_amount": agreed,
            "committed_amount": agreed * Decimal("0.85"),
            "start_date": start,
            "end_date": end,
            "synthetic": True,
        }
        if agreement is None:
            agreement = AgreementRecord(id=stable_id("agreement", number), **values)
            session.add(agreement)
        else:
            for field, value in values.items():
                setattr(agreement, field, value)
            agreement.updated_at = utc_now()
        session.flush()

        if index % 4 == 0:
            amendment_number = f"{number}-AD-01"
            amendment = session.get(
                AmendmentRecord, stable_id("amendment", amendment_number)
            )
            amendment_values = {
                "agreement_id": agreement.id,
                "amendment_number": amendment_number,
                "kind": "BOTH",
                "amount_delta": agreed * Decimal("0.10"),
                "new_end_date": end + timedelta(days=180),
                "signed_at": start + timedelta(days=180),
                "description": "[DADO SINTÉTICO] Acréscimo e prorrogação demonstrativos",
                "synthetic": True,
            }
            if amendment is None:
                session.add(
                    AmendmentRecord(
                        id=stable_id("amendment", amendment_number),
                        **amendment_values,
                    )
                )
            else:
                for field, value in amendment_values.items():
                    setattr(amendment, field, value)

        for installment, ratio in enumerate(
            (Decimal("0.40"), Decimal("0.30")), start=1
        ):
            transfer_number = f"{number}-REP-{installment:02d}"
            transfer = session.get(
                TransferRecord, stable_id("transfer", transfer_number)
            )
            transfer_values = {
                "agreement_id": agreement.id,
                "transfer_number": transfer_number,
                "amount": agreed * ratio,
                "transfer_date": start + timedelta(days=90 * installment),
                "status": "PAID" if installment == 1 or index % 3 else "SCHEDULED",
                "note": "[DADO SINTÉTICO] Parcela financeira demonstrativa",
                "synthetic": True,
            }
            if transfer is None:
                session.add(
                    TransferRecord(
                        id=stable_id("transfer", transfer_number), **transfer_values
                    )
                )
            else:
                for field, value in transfer_values.items():
                    setattr(transfer, field, value)
                transfer.updated_at = utc_now()

    session.commit()
    return {"agencies": 5, "agreements": 20, "amendments": 5, "transfers": 40}


def main() -> None:
    with SessionLocal() as session:
        counts = seed_demo(session)
    summary = ", ".join(f"{key}={value}" for key, value in counts.items())
    print(f"Synthetic demonstration seed complete: {summary}.")


if __name__ == "__main__":
    main()
