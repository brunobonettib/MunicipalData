"""Municipality HTTP routes."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Response, status

from municipaldata.api.dependencies import (
    MutationAuditorDependency,
    get_municipality_service,
    require_roles,
)
from municipaldata.schemas.error import ErrorResponse
from municipaldata.schemas.municipality import (
    MunicipalityCreate,
    MunicipalityListResponse,
    MunicipalityResponse,
    MunicipalityUpdate,
)
from municipaldata.services.municipality import MunicipalityService

router = APIRouter(
    prefix="/municipalities",
    tags=["Municipalities"],
    dependencies=[Depends(require_roles("ADMIN", "ANALYST", "VIEWER"))],
)

MunicipalityServiceDependency = Annotated[
    MunicipalityService,
    Depends(get_municipality_service),
]
IbgeCodePath = Annotated[
    str,
    Path(
        pattern=r"^42\d{5}$",
        description="Seven-digit IBGE municipality code for Santa Catarina.",
        examples=["4205407"],
    ),
]


@router.post(
    "",
    response_model=MunicipalityResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
    },
    summary="Create a municipality",
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def create_municipality(
    payload: MunicipalityCreate,
    service: MunicipalityServiceDependency,
    auditor: MutationAuditorDependency,
) -> MunicipalityResponse:
    municipality = service.create(
        ibge_code=payload.ibge_code,
        name=payload.name,
        region=payload.region,
        population=payload.population,
    )
    auditor.record("MUNICIPALITY_CREATED", "municipality", str(municipality.id))
    return MunicipalityResponse.model_validate(municipality)


@router.get(
    "",
    response_model=MunicipalityListResponse,
    status_code=status.HTTP_200_OK,
    summary="List municipalities",
)
def list_municipalities(
    service: MunicipalityServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(min_length=1, max_length=150)] = None,
    region: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    sort_by: Literal["name", "ibge_code", "population"] = "name",
    sort_order: Literal["asc", "desc"] = "asc",
) -> MunicipalityListResponse:
    municipalities, total = service.list(
        offset=offset,
        limit=limit,
        search=search,
        region=region,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return MunicipalityListResponse(
        items=[
            MunicipalityResponse.model_validate(municipality)
            for municipality in municipalities
        ],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/{ibge_code}",
    response_model=MunicipalityResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
    },
    summary="Get a municipality by IBGE code",
)
def get_municipality(
    ibge_code: IbgeCodePath,
    service: MunicipalityServiceDependency,
) -> MunicipalityResponse:
    municipality = service.get_by_ibge_code(ibge_code)
    return MunicipalityResponse.model_validate(municipality)


@router.patch(
    "/{ibge_code}",
    response_model=MunicipalityResponse,
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
    },
    summary="Update a municipality",
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def update_municipality(
    ibge_code: IbgeCodePath,
    payload: MunicipalityUpdate,
    service: MunicipalityServiceDependency,
    auditor: MutationAuditorDependency,
) -> MunicipalityResponse:
    changes = payload.model_dump(exclude_unset=True)
    municipality = service.update(
        ibge_code,
        changes=changes,
    )
    auditor.record(
        "MUNICIPALITY_UPDATED",
        "municipality",
        str(municipality.id),
        details={"changed_fields": sorted(changes)},
    )
    return MunicipalityResponse.model_validate(municipality)


@router.delete(
    "/{ibge_code}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
    },
    summary="Delete a municipality",
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def delete_municipality(
    ibge_code: IbgeCodePath,
    service: MunicipalityServiceDependency,
    auditor: MutationAuditorDependency,
) -> Response:
    municipality = service.get_by_ibge_code(ibge_code)
    service.delete(ibge_code)
    auditor.record("MUNICIPALITY_DELETED", "municipality", str(municipality.id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
