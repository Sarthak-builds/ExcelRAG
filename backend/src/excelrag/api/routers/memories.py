from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from excelrag.api.deps import get_identity, get_preferences
from excelrag.core.security import Identity
from excelrag.features.query.orchestration.preferences import Preference, PreferenceStore

router = APIRouter(prefix="/v1/memories")


class PreferenceIn(BaseModel):
    text: str


def _store(store: PreferenceStore | None) -> PreferenceStore:
    if store is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "conversation memory is off")
    return store


@router.get("", response_model=list[Preference])
async def list_preferences(
    identity: Annotated[Identity, Depends(get_identity)],
    store: Annotated[PreferenceStore | None, Depends(get_preferences)],
) -> list[Preference]:
    return await _store(store).list(identity.tenant_id, identity.user_id)


@router.post("", response_model=Preference, status_code=status.HTTP_201_CREATED)
async def add_preference(
    body: PreferenceIn,
    identity: Annotated[Identity, Depends(get_identity)],
    store: Annotated[PreferenceStore | None, Depends(get_preferences)],
) -> Preference:
    return await _store(store).add(identity.tenant_id, identity.user_id, body.text)


@router.delete("/{key}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_preference(
    key: str,
    identity: Annotated[Identity, Depends(get_identity)],
    store: Annotated[PreferenceStore | None, Depends(get_preferences)],
) -> Response:
    await _store(store).delete(identity.tenant_id, identity.user_id, key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
