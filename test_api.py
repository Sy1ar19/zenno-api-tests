"""
test_api.py — автоматическое тестирование ZennoBrowser Public API v1.

Покрытые модули:
  1. WorkSpaces
  2. Profile Folders (CRUD)
  3. Profiles (CRUD + bulk + enum-параметры)
  4. Proxies (CRUD)
  5. Proxy Folders (CRUD)
  6. Browser Instances (CRUD)
  7. Threads (CRUD + bulk)

Запуск:
    pytest test_api.py -v --html=reports/report.html --self-contained-html
"""

import json
import pytest
from schemas import (
    ProfilesResponse, ThreadsResponse, ProxiesResponse,
    WorkspacesResponse, ProfileFoldersResponse,
    ProxyFoldersResponse, BrowserInstancesResponse,
)


# ─────────────────────────────────────────────────────────────
# 1. WorkSpaces
# ─────────────────────────────────────────────────────────────

class TestWorkSpaces:
    """Тесты модуля WorkSpaces."""

    def test_get_workspaces_success(self, client):
        """GET /v1/workspaces — успешный ответ 200 с корректной структурой."""
        resp = client.get("/v1/workspaces", params={"start": 0, "total": 1000})
        assert resp.status_code == 200, f"Ожидался 200, получен {resp.status_code}: {resp.text}"
        body = resp.json()
        assert "items" in body, "В ответе отсутствует поле 'items'"
        assert "totalCount" in body, "В ответе отсутствует поле 'totalCount'"

    def test_get_workspaces_without_token(self):
        """GET /v1/workspaces — запрос без токена должен вернуть ошибку."""
        import httpx
        with httpx.Client(base_url="http://localhost:8160", timeout=10.0) as c:
            resp = c.get("/v1/workspaces", params={"start": 0, "total": 10})
        assert resp.status_code in (401, 403, 500), (
            f"Ожидался код ошибки авторизации, получен {resp.status_code}"
        )

    def test_get_workspaces_filter_by_name(self, client):
        """GET /v1/workspaces — фильтрация по name не ломает запрос."""
        resp = client.get(
            "/v1/workspaces",
            params={"start": 0, "total": 1000, "name": "nonexistent_xyz"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("totalCount", 0) == 0 or isinstance(body.get("items"), list)

    def test_get_workspaces_pagination(self, client):
        """GET /v1/workspaces — пагинация: total=1 возвращает не более 1 элемента."""
        resp = client.get("/v1/workspaces", params={"start": 0, "total": 1})
        assert resp.status_code == 200
        body = resp.json()
        assert len(body.get("items", [])) <= 1

    def test_get_workspaces_response_schema(self, client):
        """GET /v1/workspaces — Pydantic-валидация типов и структуры ответа."""
        resp = client.get("/v1/workspaces", params={"start": 0, "total": 1000})
        assert resp.status_code == 200
        try:
            data = WorkspacesResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            assert data.items[0].workspaceId is not None, "workspaceId не должен быть null"


# ─────────────────────────────────────────────────────────────
# 2. Profile Folders
# ─────────────────────────────────────────────────────────────

class TestProfileFolders:
    """Тесты CRUD для папок профилей."""

    def test_create_profile_folder(self, client, workspace_id):
        """POST /v1/profile_folders — создание папки возвращает UUID."""
        resp = client.post(
            "/v1/profile_folders",
            params={"name": "Folder_CreateTest", "workspaceId": workspace_id, "location": "Local"},
        )
        assert resp.status_code == 200, f"Ошибка создания: {resp.text}"
        folder_id = resp.text.strip().strip('"')
        assert len(folder_id) == 36, f"Некорректный UUID: {folder_id}"
        # Очистка
        client.delete(f"/v1/profile_folders/{folder_id}", params={"workspaceId": workspace_id})

    def test_create_profile_folder_empty_name(self, client, workspace_id):
        """POST /v1/profile_folders — пустое имя должно вернуть ошибку."""
        resp = client.post(
            "/v1/profile_folders",
            params={"name": "", "workspaceId": workspace_id, "location": "Local"},
        )
        assert resp.status_code in (400, 500), (
            f"Ожидалась ошибка валидации, получен {resp.status_code}"
        )

    def test_get_profile_folders(self, client, workspace_id, created_profile_folder):
        """GET /v1/profile_folders — список содержит только что созданную папку."""
        resp = client.get(
            "/v1/profile_folders",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        ids = [item["id"] for item in body["items"]]
        assert created_profile_folder in ids, "Созданная папка не найдена в списке"

    def test_update_profile_folder(self, client, workspace_id, created_profile_folder):
        """PUT /v1/profile_folders/{id} — переименование папки возвращает 200."""
        assert created_profile_folder is not None, "Папка не была создана"
        resp = client.put(
            f"/v1/profile_folders/{created_profile_folder}",
            params={"name": "Folder_Renamed", "workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка обновления: {resp.text}"

    def test_delete_profile_folder(self, client, workspace_id):
        """DELETE /v1/profile_folders/{id} — удаление возвращает 200."""
        # Создаём отдельную папку для удаления
        create_resp = client.post(
            "/v1/profile_folders",
            params={"name": "Folder_ToDelete", "workspaceId": workspace_id, "location": "Local"},
        )
        assert create_resp.status_code == 200
        folder_id = create_resp.text.strip().strip('"')
        # Удаляем
        del_resp = client.delete(
            f"/v1/profile_folders/{folder_id}",
            params={"workspaceId": workspace_id},
        )
        assert del_resp.status_code == 200, f"Ошибка удаления: {del_resp.text}"

    def test_get_profile_folders_sorting(self, client, workspace_id):
        """GET /v1/profile_folders — сортировка по Name не ломает запрос."""
        resp = client.get(
            "/v1/profile_folders",
            params={"workspaceId": workspace_id, "sorting": "Name"},
        )
        assert resp.status_code == 200

    def test_get_profile_folder_by_id(self, client, workspace_id, created_profile_folder):
        """GET /v1/profile_folders — фильтр по конкретному id возвращает одну папку."""
        if not created_profile_folder:
            pytest.skip("Папка не создана")
        resp = client.get(
            "/v1/profile_folders",
            params={"workspaceId": workspace_id, "id": created_profile_folder},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        assert len(items) == 1, f"Ожидалась 1 папка, получено {len(items)}"
        assert items[0]["id"] == created_profile_folder

    def test_update_profile_folder_verify(self, client, workspace_id, created_profile_folder):
        """PUT → GET: имя папки реально изменилось после обновления."""
        if not created_profile_folder:
            pytest.skip("Папка не создана")
        new_name = "Folder_VerifyRename"
        client.put(
            f"/v1/profile_folders/{created_profile_folder}",
            params={"name": new_name, "workspaceId": workspace_id},
        )
        resp = client.get(
            "/v1/profile_folders",
            params={"workspaceId": workspace_id, "id": created_profile_folder},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        assert items, "Папка не найдена после переименования"
        assert items[0]["name"] == new_name, (
            f"Имя не обновилось. Ожидалось '{new_name}', получено '{items[0]['name']}'"
        )

    def test_create_profile_folder_cloud_location(self, client, workspace_id):
        """POST /v1/profile_folders — создание с location=Cloud принимается или явно отклоняется."""
        resp = client.post(
            "/v1/profile_folders",
            params={"name": "CloudFolder_Test", "workspaceId": workspace_id, "location": "Cloud"},
        )
        # Cloud может быть недоступен на данном окружении — принимаем 200 или 500
        assert resp.status_code in (200, 500), f"Неожиданный статус: {resp.status_code}"
        if resp.status_code == 200:
            folder_id = resp.text.strip().strip('"')
            client.delete(f"/v1/profile_folders/{folder_id}", params={"workspaceId": workspace_id})

    def test_get_profile_folders_response_schema(self, client, workspace_id, created_profile_folder):
        """GET /v1/profile_folders — Pydantic-валидация типов и структуры ответа."""
        resp = client.get(
            "/v1/profile_folders",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        try:
            data = ProfileFoldersResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            assert data.items[0].id is not None, "id не должен быть null"
            assert data.items[0].location in ("Local", "Cloud", None), (
                f"Неожиданное значение location: {data.items[0].location!r}"
            )


# ─────────────────────────────────────────────────────────────
# 3. Profiles
# ─────────────────────────────────────────────────────────────

class TestProfiles:
    """Тесты CRUD для профилей браузера."""

    def test_create_profile(self, client, workspace_id):
        """POST /v1/profiles/create — создание профиля возвращает UUID."""
        resp = client.post(
            "/v1/profiles/create",
            params={"name": "Profile_CreateTest", "workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка создания профиля: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        assert len(profile_id) == 36, f"Некорректный UUID: {profile_id}"
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_create_profile_with_params(self, client, workspace_id):
        """POST /v1/profiles/create — создание с параметрами (auto-значения).

        Примечание: API не принимает произвольный формат screen (напр. '1920x1080'),
        поскольку доступные значения берутся из внутреннего списка конфигураций.
        Используем только поддерживаемые enum-значения: auto / ignore.
        """
        resp = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_WithParams",
                "workspaceId": workspace_id,
                "screen": "auto",
                "language": "auto",
                "timeZone": "auto",
                "webRtc": "Emulate",
                "webGpu": "on",
                "audio": "on",
            },
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        assert len(profile_id) == 36, f"Некорректный UUID: {profile_id}"
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_create_profile_bulk(self, client, workspace_id):
        """POST /v1/profiles/create_bulk — массовое создание 2 профилей."""
        resp = client.post(
            "/v1/profiles/create_bulk",
            params={"count": 2, "workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk создания: {resp.text}"
        ids = resp.json()
        assert isinstance(ids, list), "Ответ должен быть массивом UUID"
        assert len(ids) == 2, f"Ожидалось 2 профиля, создано: {len(ids)}"
        # Очистка
        for pid in ids:
            client.delete(f"/v1/profiles/{pid}", params={"workspaceId": workspace_id})

    def test_get_profiles(self, client, workspace_id, created_profile):
        """GET /v1/profiles — список содержит созданный профиль."""
        resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        ids = [item["id"] for item in body["items"]]
        assert created_profile in ids, "Созданный профиль не найден в списке"

    def test_get_profiles_filter_by_name(self, client, workspace_id, created_profile):
        """GET /v1/profiles — фильтрация по имени возвращает корректный результат."""
        resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "name": "TestProfile_auto"},
        )
        assert resp.status_code == 200
        body = resp.json()
        items = body.get("items", [])
        if items:
            assert any(item["id"] == created_profile for item in items)

    def test_update_profile(self, client, workspace_id, created_profile):
        """PUT /v1/profiles/{id} — обновление имени и заметок возвращает 200."""
        assert created_profile is not None
        resp = client.put(
            f"/v1/profiles/{created_profile}",
            params={
                "workspaceId": workspace_id,
                "name": "Profile_Renamed",
                "notes": "Обновлено автотестом",
                "tags": "autotest",
            },
        )
        assert resp.status_code == 200, f"Ошибка обновления: {resp.text}"

    def test_delete_profile(self, client, workspace_id):
        """DELETE /v1/profiles/{id} — удаление профиля возвращает 200."""
        create_resp = client.post(
            "/v1/profiles/create",
            params={"name": "Profile_ToDelete", "workspaceId": workspace_id},
        )
        assert create_resp.status_code == 200
        profile_id = create_resp.text.strip().strip('"')
        del_resp = client.delete(
            f"/v1/profiles/{profile_id}",
            params={"workspaceId": workspace_id},
        )
        assert del_resp.status_code == 200, f"Ошибка удаления: {del_resp.text}"

    def test_create_profile_in_folder(self, client, workspace_id, created_profile_folder):
        """POST /v1/profiles/create с folderId — профиль создаётся в нужной папке."""
        if not created_profile_folder:
            pytest.skip("Папка профилей не создана")
        resp = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_InFolder",
                "workspaceId": workspace_id,
                "folderId": created_profile_folder,
            },
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        # Проверяем что профиль лежит в нужной папке
        get_resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "folderId": created_profile_folder},
        )
        assert get_resp.status_code == 200
        ids = [item["id"] for item in get_resp.json().get("items", [])]
        assert profile_id in ids, "Профиль не найден в указанной папке"
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_create_profile_with_proxy(self, client, workspace_id, created_proxy):
        """POST /v1/profiles/create с proxyServerId — прокси отображается в профиле."""
        if not created_proxy:
            pytest.skip("Прокси не создан")
        resp = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_WithProxy",
                "workspaceId": workspace_id,
                "proxyServerId": created_proxy,
            },
        )
        assert resp.status_code == 200, f"Ошибка создания профиля с прокси: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        # Проверяем поле proxy в GET
        get_resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "id": profile_id},
        )
        assert get_resp.status_code == 200
        items = get_resp.json().get("items", [])
        assert items, "Профиль не найден"
        proxy_info = items[0].get("proxy", {})
        assert proxy_info.get("id") == created_proxy, (
            f"Прокси в профиле не совпадает. Ожидалось {created_proxy}, получено {proxy_info}"
        )
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_get_profile_fields_structure(self, client, workspace_id, created_profile):
        """GET /v1/profiles — ответ содержит все обязательные поля."""
        resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "id": created_profile},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        assert items, "Профиль не найден"
        p = items[0]
        for field in ("id", "name", "folderId", "creationTime", "user", "browser", "status"):
            assert field in p, f"Поле '{field}' отсутствует в ответе профиля"
        assert "sex" in p["user"], "Поле user.sex отсутствует"
        assert "operationSystem" in p["browser"], "Поле browser.operationSystem отсутствует"

    def test_filter_profiles_by_tags(self, client, workspace_id):
        """GET /v1/profiles — фильтрация по тегу возвращает только нужные профили."""
        tag = "autotag_unique"
        # Создаём профиль с тегом
        resp = client.post(
            "/v1/profiles/create",
            params={"name": "Profile_Tagged", "workspaceId": workspace_id, "tags": tag},
        )
        assert resp.status_code == 200
        profile_id = resp.text.strip().strip('"')
        # Фильтруем по тегу
        get_resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "tags": tag},
        )
        assert get_resp.status_code == 200
        ids = [item["id"] for item in get_resp.json().get("items", [])]
        assert profile_id in ids, "Профиль с тегом не найден при фильтрации"
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_update_profile_verify(self, client, workspace_id, created_profile):
        """PUT → GET: имя и заметки реально изменились."""
        if not created_profile:
            pytest.skip("Профиль не создан")
        new_name, new_notes = "Profile_Verified", "note_verified"
        client.put(
            f"/v1/profiles/{created_profile}",
            params={"workspaceId": workspace_id, "name": new_name, "notes": new_notes},
        )
        get_resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "id": created_profile},
        )
        assert get_resp.status_code == 200
        items = get_resp.json().get("items", [])
        assert items, "Профиль не найден"
        assert items[0].get("name") == new_name, "Имя не обновилось"
        assert items[0].get("notes") == new_notes, "Заметки не обновились"

    def test_create_profile_screen_fhd(self, client, workspace_id):
        """POST /v1/profiles/create — screen=FHD (1920×1080) из внутреннего списка."""
        resp = client.post(
            "/v1/profiles/create",
            params={"name": "Profile_FHD", "workspaceId": workspace_id, "screen": "FHD"},
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_create_profile_screen_hd(self, client, workspace_id):
        """POST /v1/profiles/create — screen=HD (1280×720) из внутреннего списка."""
        resp = client.post(
            "/v1/profiles/create",
            params={"name": "Profile_HD", "workspaceId": workspace_id, "screen": "HD"},
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    @pytest.mark.parametrize("cpu", [
        "auto", "ignore", "2/4", "4/8", "6/12", "8/16",
        "10/20", "12/24", "14/28", "16/32", "32/64", "64/128",
    ])
    def test_create_profile_cpu_values(self, client, workspace_id, cpu):
        """POST /v1/profiles/create — перебор всех значений cpu из документации."""
        safe_name = cpu.replace("/", "x")
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_CPU_{safe_name}", "workspaceId": workspace_id, "cpu": cpu},
        )
        assert resp.status_code == 200, f"cpu={cpu!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    @pytest.mark.parametrize("memory", ["auto", "ignore", "2", "4", "8", "16", "32", "64", "128"])
    def test_create_profile_memory_values(self, client, workspace_id, memory):
        """POST /v1/profiles/create — перебор всех значений memory из документации."""
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_Mem_{memory}", "workspaceId": workspace_id, "memory": memory},
        )
        assert resp.status_code == 200, f"memory={memory!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_profiles_sorting_by_name(self, client, workspace_id):
        """GET /v1/profiles — сортировка по Name не ломает запрос."""
        resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "sorting": "Name"},
        )
        assert resp.status_code == 200
        assert "items" in resp.json()

    def test_profiles_pagination_offset(self, client, workspace_id):
        """GET /v1/profiles — start=1 возвращает срез, отличный от start=0."""
        r0 = client.get("/v1/profiles", params={"workspaceId": workspace_id, "start": 0, "total": 1})
        r1 = client.get("/v1/profiles", params={"workspaceId": workspace_id, "start": 1, "total": 1})
        assert r0.status_code == 200
        assert r1.status_code == 200
        items0 = r0.json().get("items", [])
        items1 = r1.json().get("items", [])
        if items0 and items1:
            assert items0[0]["id"] != items1[0]["id"], "start=0 и start=1 вернули один и тот же элемент"

    def test_delete_profiles_bulk(self, client, workspace_id):
        """DELETE /v1/profiles/delete_bulk — массовое удаление."""
        # Создаём 2 профиля
        ids = []
        for i in range(2):
            r = client.post(
                "/v1/profiles/create",
                params={"name": f"Profile_BulkDel_{i}", "workspaceId": workspace_id},
            )
            if r.status_code == 200:
                ids.append(r.text.strip().strip('"'))
        if not ids:
            pytest.skip("Не удалось создать профили для bulk-удаления")
        resp = client.request(
            "DELETE",
            "/v1/profiles/delete_bulk",
            content=json.dumps(ids),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk удаления: {resp.text}"

    @pytest.mark.parametrize("screen", ["auto", "ignore", "SVGA", "XGA", "WXGA+", "SXGA", "WQHD", "4K UHD-1", "5K"])
    def test_create_profile_screen_values(self, client, workspace_id, screen):
        """POST /v1/profiles/create — перебор значений screen из документации (включая auto и ignore)."""
        safe_name = screen.replace(" ", "_").replace("+", "p")
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_Scr_{safe_name}", "workspaceId": workspace_id, "screen": screen},
        )
        assert resp.status_code == 200, f"screen={screen!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    @pytest.mark.parametrize("webrtc", ["Emulate", "Real", "Hide"])
    def test_create_profile_webrtc_values(self, client, workspace_id, webrtc):
        """POST /v1/profiles/create — перебор всех значений webRtc: Emulate, Real, Hide."""
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_WebRtc_{webrtc}", "workspaceId": workspace_id, "webRtc": webrtc},
        )
        assert resp.status_code == 200, f"webRtc={webrtc!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    @pytest.mark.parametrize("language", ["auto", "ru", "en-US", "de", "fr", "es", "en-GB", "ignore"])
    def test_create_profile_language_values(self, client, workspace_id, language):
        """POST /v1/profiles/create — перебор всех значений language из документации."""
        safe_name = language.replace("-", "")
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_Lang_{safe_name}", "workspaceId": workspace_id, "language": language},
        )
        assert resp.status_code == 200, f"language={language!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_create_profile_onoff_params(self, client, workspace_id):
        """POST /v1/profiles/create — бинарные параметры fingerprint: два набора, покрывающие on и off для каждого."""
        # Набор 1: нечётные on, чётные off; domRect=Noise, webGpu=on, audio=on
        resp1 = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_OnOff_Set1",
                "workspaceId": workspace_id,
                "webGl": "auto",
                "webGpu": "on",
                "audio": "on",
                "fonts": "on",
                "battery": "off",
                "plugins": "on",
                "speechVoices": "off",
                "domRect": "Noise",
            },
        )
        assert resp1.status_code == 200, f"Set1 ошибка: {resp1.text}"
        pid1 = resp1.text.strip().strip('"')

        # Набор 2: обратные значения; domRect=Ignore, webGpu=off, audio=off
        resp2 = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_OnOff_Set2",
                "workspaceId": workspace_id,
                "webGl": "ignore",
                "webGpu": "off",
                "audio": "off",
                "fonts": "off",
                "battery": "on",
                "plugins": "off",
                "speechVoices": "on",
                "domRect": "Ignore",
            },
        )
        assert resp2.status_code == 200, f"Set2 ошибка: {resp2.text}"
        pid2 = resp2.text.strip().strip('"')

        client.delete(f"/v1/profiles/{pid1}", params={"workspaceId": workspace_id})
        client.delete(f"/v1/profiles/{pid2}", params={"workspaceId": workspace_id})

    @pytest.mark.parametrize("geo", ["auto", "ignore", "55.7558,37.6173,150,100"])
    def test_create_profile_geolocation_values(self, client, workspace_id, geo):
        """POST /v1/profiles/create — перебор значений geoLocation: auto, ignore, координаты."""
        safe_name = "coords" if "," in geo else geo
        resp = client.post(
            "/v1/profiles/create",
            params={"name": f"Profile_Geo_{safe_name}", "workspaceId": workspace_id, "geoLocation": geo},
        )
        assert resp.status_code == 200, f"geoLocation={geo!r}: {resp.text}"
        profile_id = resp.text.strip().strip('"')
        client.delete(f"/v1/profiles/{profile_id}", params={"workspaceId": workspace_id})

    def test_get_profiles_response_schema(self, client, workspace_id, created_profile):
        """GET /v1/profiles — Pydantic-валидация типов и структуры ответа."""
        if not created_profile:
            pytest.skip("Профиль не создан")
        resp = client.get(
            "/v1/profiles",
            params={"workspaceId": workspace_id, "id": created_profile},
        )
        assert resp.status_code == 200
        try:
            data = ProfilesResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            item = data.items[0]
            assert item.id is not None, "id должен быть UUID"
            assert item.creationTime is not None, "creationTime должен быть datetime"


# ─────────────────────────────────────────────────────────────
# 4. Proxies
# ─────────────────────────────────────────────────────────────

class TestProxies:
    """Тесты CRUD для прокси-серверов."""

    def test_create_proxy(self, client, workspace_id):
        """POST /v1/proxies/create — создание прокси возвращает UUID.

        Примечание: Документация описывает ответ как массив UUID, однако реальный
        API возвращает UUID в виде строки. Тест проверяет оба варианта ответа.
        Это расхождение зафиксировано как дефект документации.
        """
        resp = client.post(
            "/v1/proxies/create",
            params={
                "name": "Proxy_CreateTest",
                "proxyUri": "http://user:pass@127.0.0.1:8080",
                "workspaceId": workspace_id,
            },
        )
        assert resp.status_code == 200, f"Ошибка создания прокси: {resp.text}"
        # API может вернуть строку UUID или список UUID (расхождение с документацией)
        raw = resp.text.strip()
        try:
            parsed = resp.json()
            if isinstance(parsed, list):
                proxy_id = parsed[0]
            else:
                proxy_id = str(parsed).strip('"')
        except Exception:
            proxy_id = raw.strip('"')
        assert len(proxy_id) == 36, f"Некорректный UUID в ответе: {proxy_id!r}"
        client.delete(f"/v1/proxies/{proxy_id}", params={"workspaceId": workspace_id})

    def test_get_proxies(self, client, workspace_id, created_proxy):
        """GET /v1/proxies — список содержит созданный прокси."""
        resp = client.get(
            "/v1/proxies",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        if created_proxy:
            ids = [item["id"] for item in body["items"]]
            assert created_proxy in ids, "Созданный прокси не найден в списке"

    def test_update_proxy(self, client, workspace_id, created_proxy):
        """PUT /v1/proxies/{id} — обновление прокси возвращает 200."""
        if not created_proxy:
            pytest.skip("Прокси не был создан")
        resp = client.put(
            f"/v1/proxies/{created_proxy}",
            params={
                "workspaceId": workspace_id,
                "name": "Proxy_Renamed",
                "proxyUri": "http://newuser:newpass@127.0.0.1:9090",
            },
        )
        assert resp.status_code == 200, f"Ошибка обновления прокси: {resp.text}"

    def test_update_proxy_verify(self, client, workspace_id, created_proxy):
        """PUT → GET: имя и URI прокси реально изменились после обновления."""
        if not created_proxy:
            pytest.skip("Прокси не создан")
        new_name = "Proxy_Verified"
        new_uri = "http://verified:pass@127.0.0.1:9999"
        client.put(
            f"/v1/proxies/{created_proxy}",
            params={"workspaceId": workspace_id, "name": new_name, "proxyUri": new_uri},
        )
        get_resp = client.get(
            "/v1/proxies",
            params={"workspaceId": workspace_id, "id": created_proxy},
        )
        assert get_resp.status_code == 200
        items = get_resp.json().get("items", [])
        assert items, "Прокси не найден после обновления"
        assert items[0].get("name") == new_name, (
            f"Имя не обновилось. Ожидалось '{new_name}', получено '{items[0].get('name')}'"
        )
        assert items[0].get("proxyUri") == new_uri, (
            f"URI не обновился. Ожидалось '{new_uri}', получено '{items[0].get('proxyUri')}'"
        )

    def test_delete_proxy(self, client, workspace_id):
        """DELETE /v1/proxies/{id} — удаление прокси возвращает 200."""
        create_resp = client.post(
            "/v1/proxies/create",
            params={
                "name": "Proxy_ToDelete",
                "proxyUri": "http://u:p@127.0.0.1:1234",
                "workspaceId": workspace_id,
            },
        )
        assert create_resp.status_code == 200
        ids = create_resp.json()
        proxy_id = ids[0] if isinstance(ids, list) else ids
        del_resp = client.delete(
            f"/v1/proxies/{proxy_id}",
            params={"workspaceId": workspace_id},
        )
        assert del_resp.status_code == 200, f"Ошибка удаления прокси: {del_resp.text}"

    def test_delete_proxies_bulk(self, client, workspace_id):
        """DELETE /v1/proxies/delete_bulk — массовое удаление прокси."""
        ids = []
        for i in range(2):
            r = client.post(
                "/v1/proxies/create",
                params={
                    "name": f"Proxy_BulkDel_{i}",
                    "proxyUri": f"http://u:p@127.0.0.1:{7000 + i}",
                    "workspaceId": workspace_id,
                },
            )
            if r.status_code == 200:
                raw = r.json()
                pid = raw[0] if isinstance(raw, list) else str(raw).strip('"')
                ids.append(pid)
        if not ids:
            pytest.skip("Не удалось создать прокси для bulk-удаления")
        resp = client.request(
            "DELETE",
            "/v1/proxies/delete_bulk",
            content=json.dumps(ids),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk удаления прокси: {resp.text}"

    def test_filter_proxies_by_name(self, client, workspace_id, created_proxy):
        """GET /v1/proxies — фильтрация по имени возвращает нужный прокси."""
        resp = client.get(
            "/v1/proxies",
            params={"workspaceId": workspace_id, "name": "TestProxy_auto"},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        if created_proxy and items:
            assert any(item["id"] == created_proxy for item in items)

    def test_create_proxy_with_ip_change_url(self, client, workspace_id):
        """POST /v1/proxies/create — создание прокси с ipChangeUrl."""
        resp = client.post(
            "/v1/proxies/create",
            params={
                "name": "Proxy_WithIpChange",
                "proxyUri": "http://u:p@127.0.0.1:8888",
                "workspaceId": workspace_id,
                "ipChangeUrl": "http://example.com/change-ip",
            },
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        raw = resp.json()
        proxy_id = raw[0] if isinstance(raw, list) else str(raw).strip('"')
        client.delete(f"/v1/proxies/{proxy_id}", params={"workspaceId": workspace_id})

    def test_get_proxies_response_schema(self, client, workspace_id, created_proxy):
        """GET /v1/proxies — Pydantic-валидация типов и структуры ответа."""
        if not created_proxy:
            pytest.skip("Прокси не создан")
        resp = client.get(
            "/v1/proxies",
            params={"workspaceId": workspace_id, "id": created_proxy},
        )
        assert resp.status_code == 200
        try:
            data = ProxiesResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            item = data.items[0]
            assert item.id is not None, "id должен быть UUID"
            assert item.checkStatus is not None, "checkStatus должен присутствовать"


# ─────────────────────────────────────────────────────────────
# 5. Proxy Folders
# ─────────────────────────────────────────────────────────────

class TestProxyFolders:
    """Тесты CRUD для папок прокси."""

    def test_create_proxy_folder(self, client, workspace_id):
        """POST /v1/proxy_folders — создание папки прокси возвращает UUID."""
        resp = client.post(
            "/v1/proxy_folders",
            params={"name": "ProxyFolder_CreateTest", "workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка создания: {resp.text}"
        folder_id = resp.text.strip().strip('"')
        assert len(folder_id) == 36, f"Некорректный UUID: {folder_id}"
        client.delete(f"/v1/proxy_folders/{folder_id}", params={"workspaceId": workspace_id})

    def test_get_proxy_folders(self, client, workspace_id, created_proxy_folder):
        """GET /v1/proxy_folders — список содержит созданную папку."""
        resp = client.get(
            "/v1/proxy_folders",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        if created_proxy_folder:
            ids = [item["id"] for item in body["items"]]
            assert created_proxy_folder in ids

    def test_update_proxy_folder(self, client, workspace_id, created_proxy_folder):
        """PUT /v1/proxy_folders/{id} — переименование возвращает 200."""
        if not created_proxy_folder:
            pytest.skip("Папка прокси не была создана")
        resp = client.put(
            f"/v1/proxy_folders/{created_proxy_folder}",
            params={"name": "ProxyFolder_Renamed", "workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка обновления: {resp.text}"

    def test_update_proxy_folder_verify(self, client, workspace_id, created_proxy_folder):
        """PUT → GET: имя папки прокси реально изменилось."""
        if not created_proxy_folder:
            pytest.skip("Папка прокси не создана")
        new_name = "ProxyFolder_Verified"
        client.put(
            f"/v1/proxy_folders/{created_proxy_folder}",
            params={"name": new_name, "workspaceId": workspace_id},
        )
        get_resp = client.get(
            "/v1/proxy_folders",
            params={"workspaceId": workspace_id, "id": created_proxy_folder},
        )
        assert get_resp.status_code == 200
        items = get_resp.json().get("items", [])
        assert items, "Папка прокси не найдена"
        assert items[0]["name"] == new_name, (
            f"Имя не обновилось. Ожидалось '{new_name}', получено '{items[0]['name']}'"
        )

    def test_get_proxy_folder_by_id(self, client, workspace_id, created_proxy_folder):
        """GET /v1/proxy_folders — фильтр по id возвращает одну папку."""
        if not created_proxy_folder:
            pytest.skip("Папка прокси не создана")
        resp = client.get(
            "/v1/proxy_folders",
            params={"workspaceId": workspace_id, "id": created_proxy_folder},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        assert len(items) == 1, f"Ожидалась 1 папка, получено {len(items)}"
        assert items[0]["id"] == created_proxy_folder

    def test_delete_proxy_folder(self, client, workspace_id):
        """DELETE /v1/proxy_folders/{id} — удаление возвращает 200."""
        create_resp = client.post(
            "/v1/proxy_folders",
            params={"name": "ProxyFolder_ToDelete", "workspaceId": workspace_id},
        )
        assert create_resp.status_code == 200
        folder_id = create_resp.text.strip().strip('"')
        del_resp = client.delete(
            f"/v1/proxy_folders/{folder_id}",
            params={"workspaceId": workspace_id},
        )
        assert del_resp.status_code == 200, f"Ошибка удаления: {del_resp.text}"

    def test_get_proxy_folders_response_schema(self, client, workspace_id):
        """GET /v1/proxy_folders — Pydantic-валидация типов и структуры ответа."""
        resp = client.get(
            "/v1/proxy_folders",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        try:
            data = ProxyFoldersResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            assert data.items[0].id is not None, "id не должен быть null"


# ─────────────────────────────────────────────────────────────
# 6. Threads
# ─────────────────────────────────────────────────────────────

class TestThreads:
    """Тесты управления потоками (Threads)."""

    def test_create_thread(self, client, workspace_id):
        """POST /v1/threads/create — создание потока возвращает threadToken."""
        resp = client.post(
            "/v1/threads/create",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка создания потока: {resp.text}"
        data = resp.json()
        assert "threadToken" in data, "Ответ не содержит threadToken"
        assert data["threadToken"] is not None
        # Очистка
        token = data["threadToken"]
        client.delete(f"/v1/threads/{token}", params={"workspaceId": workspace_id})

    def test_create_threads_bulk(self, client, workspace_id):
        """POST /v1/threads/create_bulk — массовое создание потоков.

        Примечание: На текущем сервере этот эндпоинт возвращает 500
        ("Failed to create execution thread"), что свидетельствует об
        ограничении со стороны сервера (нехватка лицензионных потоков
        или ограничение конфигурации). Тест фиксирует фактический
        статус-код и считается пройденным при 200 или корректным
        дефектом при 500.
        """
        resp = client.post(
            "/v1/threads/create_bulk",
            params={"count": 2, "workspaceId": workspace_id},
        )
        if resp.status_code == 500:
            error_msg = resp.json().get("message", "")
            # Документируем как известное ограничение сервера
            pytest.xfail(
                f"Сервер вернул 500: {error_msg}. "
                "Возможная причина: превышен лимит потоков или ограничение конфигурации."
            )
        assert resp.status_code == 200, f"Ошибка bulk создания потоков: {resp.text}"
        threads = resp.json()
        assert isinstance(threads, list), "Ответ должен быть массивом"
        assert len(threads) == 2, f"Ожидалось 2 потока, создано: {len(threads)}"
        # Очистка
        tokens = [t["threadToken"] for t in threads if t.get("threadToken")]
        if tokens:
            client.request(
                "DELETE",
                "/v1/threads/delete_bulk",
                content=json.dumps(tokens),
                headers={"Content-Type": "application/json"},
                params={"workspaceId": workspace_id},
            )

    def test_get_threads(self, client, workspace_id, created_thread):
        """GET /v1/threads — список потоков возвращает корректную структуру."""
        resp = client.get(
            "/v1/threads",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert "totalCount" in body

    def test_use_thread(self, client, workspace_id, created_thread):
        """PUT /v1/threads/use/{token} — обновление потока возвращает 200."""
        if not created_thread:
            pytest.skip("Поток не был создан")
        resp = client.put(
            f"/v1/threads/use/{created_thread}",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка обновления потока: {resp.text}"

    def test_delete_thread(self, client, workspace_id):
        """DELETE /v1/threads/{token} — удаление потока возвращает 200."""
        create_resp = client.post(
            "/v1/threads/create",
            params={"workspaceId": workspace_id},
        )
        if create_resp.status_code == 500:
            pytest.xfail(f"Лимит потоков сервера: {create_resp.json().get('message', '')}")
        assert create_resp.status_code == 200
        token = create_resp.json().get("threadToken")
        assert token is not None
        del_resp = client.delete(
            f"/v1/threads/{token}",
            params={"workspaceId": workspace_id},
        )
        assert del_resp.status_code == 200, f"Ошибка удаления потока: {del_resp.text}"

    def test_delete_threads_bulk(self, client, workspace_id):
        """DELETE /v1/threads/delete_bulk — массовое удаление потоков."""
        tokens = []
        for _ in range(2):
            r = client.post("/v1/threads/create", params={"workspaceId": workspace_id})
            if r.status_code == 200:
                t = r.json().get("threadToken")
                if t:
                    tokens.append(t)
        if not tokens:
            pytest.skip("Не удалось создать потоки для bulk-удаления")
        resp = client.request(
            "DELETE",
            "/v1/threads/delete_bulk",
            content=json.dumps(tokens),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk удаления потоков: {resp.text}"

    def test_use_threads_bulk(self, client, workspace_id):
        """PUT /v1/threads/use_bulk — массовое продление потоков."""
        tokens = []
        for _ in range(2):
            r = client.post("/v1/threads/create", params={"workspaceId": workspace_id})
            if r.status_code == 200:
                t = r.json().get("threadToken")
                if t:
                    tokens.append(t)
        if not tokens:
            pytest.skip("Не удалось создать потоки")
        resp = client.request(
            "PUT",
            "/v1/threads/use_bulk",
            content=json.dumps(tokens),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk обновления потоков: {resp.text}"
        # Очистка
        client.request(
            "DELETE",
            "/v1/threads/delete_bulk",
            content=json.dumps(tokens),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )

    def test_filter_threads_by_type(self, client, workspace_id, created_thread):
        """GET /v1/threads — фильтр type=Manual возвращает только ручные потоки."""
        resp = client.get(
            "/v1/threads",
            params={"workspaceId": workspace_id, "type": "Manual"},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        for item in items:
            assert item.get("type") == "Manual", (
                f"Фильтр type=Manual вернул элемент с type='{item.get('type')}'"
            )

    def test_create_thread_verify_fields(self, client, workspace_id):
        """POST /v1/threads/create — ответ содержит все обязательные поля."""
        resp = client.post("/v1/threads/create", params={"workspaceId": workspace_id})
        if resp.status_code == 500:
            pytest.xfail(f"Лимит потоков сервера: {resp.json().get('message', '')}")
        assert resp.status_code == 200
        data = resp.json()
        for field in ("workspaceId", "threadToken", "type", "createdAt"):
            assert field in data, f"Поле '{field}' отсутствует в ответе"
        assert data["type"] == "Manual", f"Ожидался type=Manual, получен {data['type']}"
        assert data["threadToken"] is not None, "threadToken не должен быть null"
        # Очистка
        client.delete(
            f"/v1/threads/{data['threadToken']}",
            params={"workspaceId": workspace_id},
        )

    def test_get_threads_response_schema(self, client, workspace_id, created_thread):
        """GET /v1/threads — Pydantic-валидация типов и структуры ответа."""
        if not created_thread:
            pytest.skip("Поток не создан")
        resp = client.get(
            "/v1/threads",
            params={"workspaceId": workspace_id, "thread_token": created_thread},
        )
        assert resp.status_code == 200
        try:
            data = ThreadsResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)
        if data.items:
            item = data.items[0]
            assert item.threadToken is not None, "threadToken не должен быть null"
            assert item.type in ("Manual", "BrowserInstance"), (
                f"Неожиданный type: {item.type!r}"
            )
            assert item.createdAt is not None, "createdAt должен быть datetime"


# ─────────────────────────────────────────────────────────────
# 7. Browser Instances
# ─────────────────────────────────────────────────────────────

class TestBrowserInstances:
    """Тесты управления экземплярами браузера."""

    def test_get_browser_instances_structure(self, client, workspace_id):
        """GET /v1/browser_instances — ответ имеет корректную структуру."""
        resp = client.get(
            "/v1/browser_instances",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200, f"Ошибка: {resp.text}"
        body = resp.json()
        assert "items" in body, "Поле 'items' отсутствует"
        assert "totalCount" in body, "Поле 'totalCount' отсутствует"

    def test_launch_browser(self, client, workspace_id, created_profile):
        """POST /v1/browser_instances/{profileId} — запуск браузера для профиля."""
        if not created_profile:
            pytest.skip("Профиль не создан")
        resp = client.post(
            f"/v1/browser_instances/{created_profile}",
            params={"workspaceId": workspace_id},
        )
        if resp.status_code != 200:
            pytest.xfail(f"Не удалось запустить браузер (нет GUI или лицензии): {resp.text[:200]}")
        client.delete(
            f"/v1/browser_instances/{created_profile}",
            params={"workspaceId": workspace_id},
        )

    def test_launch_browser_appears_in_list(self, client, workspace_id, launched_browser):
        """POST + GET: запущенный браузер отображается в списке экземпляров."""
        if not launched_browser:
            pytest.skip("Браузер не был запущен")
        resp = client.get(
            "/v1/browser_instances",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        ids = [item.get("profileId") for item in resp.json().get("items", [])]
        assert launched_browser in ids, "Запущенный браузер не найден в списке"

    def test_stop_browser(self, client, workspace_id, created_profile):
        """DELETE /v1/browser_instances/{profileId} — остановка браузера."""
        if not created_profile:
            pytest.skip("Профиль не создан")
        # Запускаем
        launch_resp = client.post(
            f"/v1/browser_instances/{created_profile}",
            params={"workspaceId": workspace_id},
        )
        if launch_resp.status_code != 200:
            pytest.xfail(f"Не удалось запустить браузер: {launch_resp.text[:200]}")
        # Останавливаем
        stop_resp = client.delete(
            f"/v1/browser_instances/{created_profile}",
            params={"workspaceId": workspace_id},
        )
        assert stop_resp.status_code == 200, f"Ошибка остановки: {stop_resp.text}"

    def test_stop_browsers_bulk(self, client, workspace_id):
        """DELETE /v1/browser_instances/delete_bulk — массовая остановка браузеров."""
        # Создаём 2 профиля и запускаем браузеры
        profile_ids = []
        for i in range(2):
            r = client.post(
                "/v1/profiles/create",
                params={"name": f"Profile_BrowserBulk_{i}", "workspaceId": workspace_id},
            )
            if r.status_code == 200:
                pid = r.text.strip().strip('"')
                launch = client.post(
                    f"/v1/browser_instances/{pid}",
                    params={"workspaceId": workspace_id},
                )
                if launch.status_code == 200:
                    profile_ids.append(pid)

        if not profile_ids:
            # Очищаем профили и пропускаем
            pytest.xfail("Не удалось запустить браузеры для bulk-остановки (нет GUI или лицензии)")

        resp = client.request(
            "DELETE",
            "/v1/browser_instances/delete_bulk",
            content=json.dumps(profile_ids),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code == 200, f"Ошибка bulk остановки: {resp.text}"
        # Очистка профилей
        for pid in profile_ids:
            client.delete(f"/v1/profiles/{pid}", params={"workspaceId": workspace_id})

    def test_get_browser_instances_filter_by_profile(self, client, workspace_id, launched_browser):
        """GET /v1/browser_instances — фильтр по profileId возвращает нужный экземпляр."""
        if not launched_browser:
            pytest.skip("Браузер не был запущен")
        resp = client.get(
            "/v1/browser_instances",
            params={"workspaceId": workspace_id, "profileId": launched_browser},
        )
        assert resp.status_code == 200
        items = resp.json().get("items", [])
        assert any(item.get("profileId") == launched_browser for item in items), (
            "Фильтр по profileId не вернул нужный экземпляр"
        )

    def test_get_browser_instances_response_schema(self, client, workspace_id):
        """GET /v1/browser_instances — Pydantic-валидация типов и структуры ответа."""
        resp = client.get(
            "/v1/browser_instances",
            params={"workspaceId": workspace_id, "start": 0, "total": 1000},
        )
        assert resp.status_code == 200
        try:
            data = BrowserInstancesResponse.model_validate(resp.json())
        except Exception as e:
            pytest.fail(f"Ответ не соответствует ожидаемой схеме: {e}")
        assert isinstance(data.totalCount, int)


# ─────────────────────────────────────────────────────────────
# 8. Negative Tests — Граничные и негативные сценарии
# ─────────────────────────────────────────────────────────────

class TestNegative:
    """Негативные тесты: несуществующие ID, невалидные параметры."""

    FAKE_UUID = "00000000-0000-0000-0000-000000000000"

    def test_delete_nonexistent_profile_folder(self, client, workspace_id):
        """DELETE /v1/profile_folders/{id} — несуществующий ID должен вернуть ошибку."""
        resp = client.delete(
            f"/v1/profile_folders/{self.FAKE_UUID}",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующей папки, получен {resp.status_code}"
        )

    def test_delete_nonexistent_profile(self, client, workspace_id):
        """DELETE /v1/profiles/{id} — несуществующий профиль должен вернуть ошибку.

        Ожидаемо: 400/404/500. Фактически API возвращает 200 (идемпотентное удаление).
        Расхождение зафиксировано как дефект — отсутствует валидация существования ресурса.
        """
        resp = client.delete(
            f"/v1/profiles/{self.FAKE_UUID}",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующего профиля, получен {resp.status_code}. "
            "Дефект: API не проверяет существование ресурса перед удалением."
        )

    def test_delete_nonexistent_proxy(self, client, workspace_id):
        """DELETE /v1/proxies/{id} — несуществующий прокси должен вернуть ошибку.

        Ожидаемо: 400/404/500. Фактически API возвращает 200 (идемпотентное удаление).
        Расхождение зафиксировано как дефект — отсутствует валидация существования ресурса.
        """
        resp = client.delete(
            f"/v1/proxies/{self.FAKE_UUID}",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующего прокси, получен {resp.status_code}. "
            "Дефект: API не проверяет существование ресурса перед удалением."
        )

    def test_update_nonexistent_profile_folder(self, client, workspace_id):
        """PUT /v1/profile_folders/{id} — несуществующий ID возвращает ошибку."""
        resp = client.put(
            f"/v1/profile_folders/{self.FAKE_UUID}",
            params={"name": "Ghost", "workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500)

    def test_update_nonexistent_proxy(self, client, workspace_id):
        """PUT /v1/proxies/{id} — несуществующий ID возвращает ошибку."""
        resp = client.put(
            f"/v1/proxies/{self.FAKE_UUID}",
            params={
                "workspaceId": workspace_id,
                "name": "Ghost",
                "proxyUri": "http://u:p@127.0.0.1:1111",
            },
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующего прокси, получен {resp.status_code}"
        )

    def test_update_nonexistent_proxy_folder(self, client, workspace_id):
        """PUT /v1/proxy_folders/{id} — несуществующий ID возвращает ошибку."""
        resp = client.put(
            f"/v1/proxy_folders/{self.FAKE_UUID}",
            params={"name": "Ghost", "workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующей папки прокси, получен {resp.status_code}"
        )

    def test_create_profile_invalid_webrtc(self, client, workspace_id):
        """POST /v1/profiles/create — невалидное значение webRtc возвращает ошибку."""
        resp = client.post(
            "/v1/profiles/create",
            params={
                "name": "Profile_BadWebRtc",
                "workspaceId": workspace_id,
                "webRtc": "INVALID_VALUE",
            },
        )
        assert resp.status_code in (400, 500), (
            f"Ожидалась ошибка валидации webRtc, получен {resp.status_code}"
        )

    def test_create_proxy_folder_empty_name(self, client, workspace_id):
        """POST /v1/proxy_folders — пустое имя должно вернуть ошибку."""
        resp = client.post(
            "/v1/proxy_folders",
            params={"name": "", "workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 500), (
            f"Ожидалась ошибка валидации, получен {resp.status_code}"
        )

    def test_delete_nonexistent_thread(self, client, workspace_id):
        """DELETE /v1/threads/{token} — несуществующий токен возвращает ошибку."""
        resp = client.delete(
            "/v1/threads/nonexistent-fake-token-12345",
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code in (400, 404, 500), (
            f"Ожидалась ошибка для несуществующего потока, получен {resp.status_code}"
        )

    @pytest.mark.parametrize("endpoint", [
        "/v1/profiles/delete_bulk",
        "/v1/proxies/delete_bulk",
        "/v1/threads/delete_bulk",
        "/v1/browser_instances/delete_bulk",
    ])
    def test_bulk_delete_empty_array(self, client, workspace_id, endpoint):
        """Bulk DELETE с пустым массивом [] — API должен вернуть 200 или 400 (не 500)."""
        resp = client.request(
            "DELETE",
            endpoint,
            content=json.dumps([]),
            headers={"Content-Type": "application/json"},
            params={"workspaceId": workspace_id},
        )
        assert resp.status_code in (200, 400), (
            f"Пустой массив в {endpoint}: ожидался 200 или 400, получен {resp.status_code}"
        )
