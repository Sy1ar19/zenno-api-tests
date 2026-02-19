"""
schemas.py — Pydantic-модели для валидации схем ответов ZennoBrowser Public API v1.

Использование в тестах:
    from schemas import ProfilesResponse, ThreadsResponse, ProxiesResponse

    data = ProfilesResponse.model_validate(resp.json())
    assert isinstance(data.totalCount, int)
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


# ─── Профили ────────────────────────────────────────────────────────────────────

class UserProfile(BaseModel):
    sex: Optional[str] = None
    name: Optional[str] = None
    surname: Optional[str] = None
    age: Optional[int] = None
    country: Optional[str] = None


class OSInfo(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None


class BrandInfo(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None


class BrowserInfo(BaseModel):
    operationSystem: Optional[OSInfo] = None
    brand: Optional[BrandInfo] = None


class ProxyRef(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None


class TagRef(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None


class ProfileItem(BaseModel):
    id: UUID
    name: Optional[str] = None
    folderId: Optional[str] = None
    creationTime: datetime
    user: Optional[UserProfile] = None
    browser: Optional[BrowserInfo] = None
    proxy: Optional[ProxyRef] = None
    status: Optional[str] = None
    usedTimeSeconds: Optional[int] = None
    lastStartTime: Optional[str] = None
    lastErrorMessage: Optional[str] = None
    tags: Optional[List[TagRef]] = None
    notes: Optional[str] = None


class ProfilesResponse(BaseModel):
    totalCount: int
    items: List[ProfileItem]


# ─── Потоки ─────────────────────────────────────────────────────────────────────

class ThreadItem(BaseModel):
    workspaceId: int
    threadToken: str
    type: str
    createdAt: datetime


class ThreadsResponse(BaseModel):
    totalCount: int
    items: List[ThreadItem]


# ─── Прокси ─────────────────────────────────────────────────────────────────────

class ProxyItem(BaseModel):
    id: UUID
    folderId: Optional[str] = None
    name: Optional[str] = None
    proxyUri: Optional[str] = None
    checkStatus: Optional[str] = None
    checkStatusLastUpdateTime: Optional[str] = None
    ipChangeUrl: Optional[str] = None


class ProxiesResponse(BaseModel):
    totalCount: int
    items: List[ProxyItem]


# ─── WorkSpaces ──────────────────────────────────────────────────────────────────

class WorkspaceItem(BaseModel):
    workspaceId: int
    name: Optional[str] = None
    role: Optional[str] = None


class WorkspacesResponse(BaseModel):
    totalCount: int
    items: List[WorkspaceItem]


# ─── Profile Folders ─────────────────────────────────────────────────────────────

class ProfileFolderItem(BaseModel):
    id: UUID
    name: Optional[str] = None
    location: Optional[str] = None
    quantity: Optional[int] = None


class ProfileFoldersResponse(BaseModel):
    totalCount: int
    items: List[ProfileFolderItem]


# ─── Proxy Folders ───────────────────────────────────────────────────────────────

class ProxyFolderItem(BaseModel):
    id: UUID
    name: Optional[str] = None
    location: Optional[str] = None
    quantity: Optional[int] = None


class ProxyFoldersResponse(BaseModel):
    totalCount: int
    items: List[ProxyFolderItem]


# ─── Browser Instances ───────────────────────────────────────────────────────────

class BrowserInstanceItem(BaseModel):
    profileId: UUID
    workspaceId: int


class BrowserInstancesResponse(BaseModel):
    totalCount: int
    items: List[BrowserInstanceItem]
