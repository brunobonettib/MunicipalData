"""Tests for municipality API behavior."""

from fastapi import status
from fastapi.testclient import TestClient

BASE_URL = "/api/v1/municipalities"


def _municipality_payload(
    *,
    ibge_code: str = "4299999",
    name: str = "Synthetic Municipality",
) -> dict[str, object]:
    return {
        "ibge_code": ibge_code,
        "name": name,
        "region": "Synthetic Region",
        "population": 12_345,
    }


def _create_municipality(
    client: TestClient,
    *,
    ibge_code: str = "4299999",
    name: str = "Synthetic Municipality",
) -> dict[str, object]:
    response = client.post(
        BASE_URL,
        json=_municipality_payload(ibge_code=ibge_code, name=name),
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


def test_create_municipality_normalizes_and_returns_resource(
    client: TestClient,
) -> None:
    payload = _municipality_payload(name="  Synthetic   Municipality  ")

    response = client.post(BASE_URL, json=payload)

    assert response.status_code == status.HTTP_201_CREATED
    body = response.json()
    assert body["id"]
    assert body["ibge_code"] == "4299999"
    assert body["name"] == "Synthetic Municipality"
    assert body["region"] == "Synthetic Region"
    assert body["state"] == "SC"
    assert body["population"] == 12_345
    assert body["data_source"] == "manual"
    assert body["created_at"] == body["updated_at"]


def test_list_municipalities_is_paginated_and_ordered(client: TestClient) -> None:
    _create_municipality(client, ibge_code="4299998", name="Zulu Synthetic")
    _create_municipality(client, ibge_code="4299999", name="Alpha Synthetic")

    response = client.get(BASE_URL, params={"offset": 0, "limit": 1})

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["total"] == 2
    assert response.json()["offset"] == 0
    assert response.json()["limit"] == 1
    assert [item["name"] for item in response.json()["items"]] == ["Alpha Synthetic"]


def test_get_municipality_by_ibge_code(client: TestClient) -> None:
    created = _create_municipality(client)

    response = client.get(f"{BASE_URL}/4299999")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == created


def test_list_municipalities_supports_search_region_and_sort(
    client: TestClient,
) -> None:
    _create_municipality(client, ibge_code="4299998", name="Zulu Synthetic")
    _create_municipality(client, ibge_code="4299999", name="Município Synthetic")

    response = client.get(
        BASE_URL,
        params={
            "search": "municipio",
            "region": "Synthetic Region",
            "sort_by": "ibge_code",
            "sort_order": "desc",
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert [item["ibge_code"] for item in response.json()["items"]] == [
        "4299999",
    ]


def test_duplicate_ibge_code_returns_conflict(client: TestClient) -> None:
    _create_municipality(client)

    response = client.post(BASE_URL, json=_municipality_payload())

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {
        "code": "municipality_already_exists",
        "message": "Municipality with IBGE code '4299999' already exists.",
    }


def test_update_municipality_changes_only_provided_fields(client: TestClient) -> None:
    created = _create_municipality(client)

    response = client.patch(
        f"{BASE_URL}/4299999",
        json={"name": "Updated Synthetic Municipality", "population": None},
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["name"] == "Updated Synthetic Municipality"
    assert body["region"] == created["region"]
    assert body["population"] is None
    assert body["created_at"] == created["created_at"]


def test_delete_municipality_removes_resource(client: TestClient) -> None:
    _create_municipality(client)

    delete_response = client.delete(f"{BASE_URL}/4299999")
    get_response = client.get(f"{BASE_URL}/4299999")

    assert delete_response.status_code == status.HTTP_204_NO_CONTENT
    assert delete_response.content == b""
    assert get_response.status_code == status.HTTP_404_NOT_FOUND
    assert get_response.json()["code"] == "municipality_not_found"


def test_missing_municipality_returns_standard_not_found(client: TestClient) -> None:
    response = client.get(f"{BASE_URL}/4299999")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {
        "code": "municipality_not_found",
        "message": "Municipality with IBGE code '4299999' was not found.",
    }


def test_invalid_payload_returns_safe_validation_details(client: TestClient) -> None:
    response = client.post(
        BASE_URL,
        json={
            "ibge_code": "123",
            "name": "Synthetic Municipality",
            "region": "Synthetic Region",
            "population": -1,
            "unexpected": "not allowed",
        },
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    body = response.json()
    assert body["code"] == "validation_error"
    assert body["message"] == "Request validation failed."
    assert {detail["field"] for detail in body["details"]} == {
        "body.ibge_code",
        "body.population",
        "body.unexpected",
    }
    assert all("input" not in detail for detail in body["details"])


def test_invalid_ibge_path_returns_standard_validation_error(
    client: TestClient,
) -> None:
    response = client.get(f"{BASE_URL}/invalid")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["code"] == "validation_error"
    assert response.json()["details"][0]["field"] == "path.ibge_code"


def test_empty_update_is_rejected(client: TestClient) -> None:
    _create_municipality(client)

    response = client.patch(f"{BASE_URL}/4299999", json={})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["code"] == "validation_error"


def test_unknown_route_uses_standard_error_envelope(client: TestClient) -> None:
    response = client.get("/not-a-route")

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"code": "http_error", "message": "Not Found"}
