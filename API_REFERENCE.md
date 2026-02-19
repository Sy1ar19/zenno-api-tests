# ZennoBrowser Public API — Справочник запросов

> **Base URL:** `http://localhost:8160`
> **Версия API:** `v1`
> **Аутентификация:** заголовок `Api-Token: <YOUR_TOKEN>`

---

## Содержание

1. [Получение токена](#получение-токена)
2. [WorkSpaces](#workspaces)
3. [Profile Folders — Папки профилей](#profile-folders--папки-профилей)
4. [Profiles — Профили браузера](#profiles--профили-браузера)
5. [Proxies — Прокси-серверы](#proxies--прокси-серверы)
6. [Proxy Folders — Папки прокси](#proxy-folders--папки-прокси)
7. [Browser Instances — Экземпляры браузера](#browser-instances--экземпляры-браузера)
8. [Threads — Потоки](#threads--потоки)
9. [Допустимые значения параметров](#допустимые-значения-параметров)

---

## Получение токена

1. Войдите в UserArea2 с активной подпиской ZennoBrowser
2. Откройте раздел **ZennoBrowser** в верхней части главной страницы
3. Нажмите **API Control**
4. Укажите имя токена (минимум 3 символа)
5. Выберите срок действия (7, 30, 60 дней и др.)
6. Нажмите **Generate token** и сохраните токен

> **Важно:** После закрытия окна скопировать токен повторно невозможно.
> После удаления токен продолжает работать ещё 1,5–2 часа.

---

## WorkSpaces

### GET Получить список рабочих областей

```
GET /v1/workspaces
```

**Описание:** Возвращает список рабочих областей, доступных текущему пользователю.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `start` | integer | int32 | `0` | Начальный индекс для пагинации |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `id` | integer | int64 | *(пусто)* | Фильтр по ID рабочей области |
| `name` | string | — | *(пусто)* | Фильтр по имени рабочей области |
| `roles` | string | — | *(пусто)* | Фильтр по ролям |

**cURL:**
```bash
curl 'http://localhost:8160/v1/workspaces?start=0&total=1000&id=&name=&roles=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | `{ "totalCount": 1, "items": [{ "workspaceId": 1, "name": null, "role": "Owner" }] }` |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

## Profile Folders — Папки профилей

### GET Получить список папок профилей

```
GET /v1/profile_folders
```

**Описание:** Возвращает список папок в указанной рабочей области. Поддерживает фильтрацию, сортировку, пагинацию.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области. `-1` — по умолчанию |
| `start` | integer | int32 | `0` | Начальный индекс (с нуля) |
| `total` | integer | int32 | `1000` | Максимальное количество папок |
| `id` | string | uuid | *(пусто)* | Фильтр по ID папки |
| `name` | string | — | *(пусто)* | Фильтр по имени |
| `sorting` | string | — | *(пусто)* | Сортировка: `Id`, `Name`, `FolderType`, `Quantity` |
| `location` | string (enum) | — | `Local` | Расположение: `Local` или `Cloud` |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profile_folders?workspaceId=-1&start=0&total=1000&id=&name=&sorting=&location=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | `{ "totalCount": 1, "items": [{ "id": "123e4567-...", "name": null, "location": "Local", "quantity": 1 }] }` |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### POST Создать папку профилей

```
POST /v1/profile_folders
```

**Описание:** Создаёт новую папку профилей. Нужно убедиться, что `workspaceId` и `location` корректны.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `name` | string | — | — | Имя папки. **Обязательно**, не может быть пустым |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `location` | string (enum) | — | `Local` | Расположение: `Local` или `Cloud` |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profile_folders?name=MyFolder&workspaceId=-1&location=Local' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | UUID новой папки: `"123e4567-e89b-12d3-a456-426614174000"` |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### PUT Переименовать папку профилей

```
PUT /v1/profile_folders/{profileFolderId}
```

**Описание:** Изменяет имя папки профилей. `{profileFolderId}` указывается в пути.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileFolderId` | string | uuid | — | **В пути URL.** ID изменяемой папки |
| `name` | string | — | — | Новое имя папки |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profile_folders/{profileFolderId}?name=NewName&workspaceId=-1' \
  --request PUT \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | *(пусто)* |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### DELETE Удалить папку профилей

```
DELETE /v1/profile_folders/{profileFolderId}
```

**Описание:** Удаляет папку профилей. `profileFolderId` должен совпадать с существующей папкой в указанной рабочей области.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileFolderId` | string | uuid | — | **В пути URL.** ID удаляемой папки |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profile_folders/{profileFolderId}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | *(пусто)* |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

## Profiles — Профили браузера

### GET Получить список профилей

```
GET /v1/profiles
```

**Описание:** Возвращает список профилей с атрибутами из указанной рабочей области и папки.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `start` | integer | int32 | `0` | Начальный индекс |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `folderId` | string | uuid | *(пусто)* | Фильтр по папке |
| `id` | string | uuid | *(пусто)* | Фильтр по ID профиля |
| `name` | string | — | *(пусто)* | Фильтр по имени |
| `tags` | string | — | *(пусто)* | Фильтр по тегам (через пробел) |
| `sorting` | string | — | *(пусто)* | Сортировка: `Id`, `Name`, `CreationTime`, `User.Sex`, `User.Name`, `User.Surname`, `User.Age`, `User.Country`, `OperationSystem.Name`, `OperationSystem.Version`, `Brand.Name`, `Brand.Version`, `Proxy`, `Proxy.Name`, `ProfileState.DisplayStatus`, `Status`, `UsedTime`, `LastStartTime`, `LastErrorMessage`, `Tags`, `Notes` |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles?workspaceId=-1&start=0&total=1000&folderId=&id=&name=&tags=&sorting=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "totalCount": 1,
  "items": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "name": null,
      "folderId": "123e4567-e89b-12d3-a456-426614174000",
      "creationTime": "2025-07-25T09:34:29.768Z",
      "user": { "sex": "Male", "name": null, "surname": null, "age": 1, "country": null },
      "browser": {
        "operationSystem": { "name": null, "version": null },
        "brand": { "name": null, "version": null }
      },
      "proxy": { "id": "123e4567-...", "name": null },
      "status": null,
      "usedTimeSeconds": null,
      "lastStartTime": null,
      "lastErrorMessage": null,
      "tags": [{ "name": null, "color": null }],
      "notes": null
    }
  ]
}
```

---

### POST Создать профиль

```
POST /v1/profiles/create
```

**Описание:** Создаёт новый профиль браузера. Все параметры опциональны, если не указано иное.

**Параметры запроса:**

| Параметр | Тип | По умолчанию | Допустимые значения |
|---|---|---|---|
| `name` | string | — | Имя профиля |
| `workspaceId` | integer | `-1` | ID рабочей области |
| `folderId` | string (uuid) | *(пусто)* | ID папки |
| `screen` | string | *(пусто)* | `auto`, `ignore`, или имя разрешения (см. [список](#разрешения-экрана-screen)) |
| `cpu` | string | *(пусто)* | `auto`, `ignore`, `2/4`, `4/8`, `6/12`, `8/16`, `10/20`, `12/24`, `14/28`, `16/32`, `32/64`, `64/128` |
| `memory` | string | *(пусто)* | `auto`, `ignore`, `2`, `4`, `8`, `16`, `32`, `64`, `128` |
| `language` | string | *(пусто)* | `auto`, `ignore`, `ru`, `en-US`, `de`, `fr`, `es`, `en-GB` |
| `geoLocation` | string | *(пусто)* | `auto`, `ignore`, или координаты: `Latitude,Longitude,Altitude,Accuracy,...` |
| `timeZone` | string | *(пусто)* | `auto`, `ignore`, или значение (напр. `Europe/Moscow`) |
| `webGl` | string | *(пусто)* | `auto`, `ignore` |
| `webGpu` | string | *(пусто)* | `on`, `off` |
| `webRtc` | string | *(пусто)* | `Emulate`, `Real`, `Hide` |
| `domRect` | string | *(пусто)* | `Ignore`, `Noise` |
| `audio` | string | *(пусто)* | `on`, `off` |
| `fonts` | string | *(пусто)* | `on`, `off` |
| `battery` | string | *(пусто)* | `on`, `off` |
| `plugins` | string | *(пусто)* | `on`, `off` |
| `proxyServerId` | string (uuid) | *(пусто)* | ID прокси-сервера |
| `speechVoices` | string | *(пусто)* | `on`, `off` |
| `cookies` | string | *(пусто)* | Конфигурация cookies |
| `notes` | string | *(пусто)* | Примечания к профилю |
| `tags` | string | *(пусто)* | Теги через пробел (напр. `tag1 tag2`) |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles/create?name=MyProfile&workspaceId=-1&screen=auto&language=auto&timeZone=auto&webRtc=Emulate' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | UUID нового профиля: `"123e4567-e89b-12d3-a456-426614174000"` |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### POST Создать профили массово

```
POST /v1/profiles/create_bulk
```

**Описание:** Создаёт несколько профилей за один запрос. Все параметры — опциональны.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `count` | integer | int32 | — | **Обязательно.** Количество создаваемых профилей |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `folderId` | string | uuid | *(пусто)* | ID папки |
| `screen` | string | — | *(пусто)* | См. [список разрешений](#разрешения-экрана-screen) |
| `cpu` | string | — | *(пусто)* | `auto`, `ignore`, или количество ядер |
| `memory` | string | — | *(пусто)* | `auto`, `ignore`, или размер в ГБ |
| `language` | string | — | *(пусто)* | `auto`, `ignore`, или локаль |
| `geoLocation` | string | — | *(пусто)* | `auto`, `ignore`, или координаты |
| `timeZone` | string | — | *(пусто)* | `auto`, `ignore`, или timezone |
| `webGl` | string | — | *(пусто)* | `auto`, `ignore` |
| `webGpu` | string | — | *(пусто)* | `on`, `off` |
| `webRtc` | string | — | *(пусто)* | `Emulate`, `Real`, `Hide` |
| `domRect` | string | — | *(пусто)* | `Ignore`, `Noise` |
| `audio` | string | — | *(пусто)* | `on`, `off` |
| `fonts` | string | — | *(пусто)* | `on`, `off` |
| `battery` | string | — | *(пусто)* | `on`, `off` |
| `plugins` | string | — | *(пусто)* | `on`, `off` |
| `proxyServerId` | string | uuid | *(пусто)* | ID прокси-сервера |
| `speechVoices` | string | — | *(пусто)* | `on`, `off` |
| `tags` | string | — | *(пусто)* | Теги через пробел |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles/create_bulk?count=5&workspaceId=-1&screen=auto&language=auto' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | Массив UUID: `["123e4567-...", "456e7890-..."]` |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### PUT Обновить профиль

```
PUT /v1/profiles/{profileId}
```

**Описание:** Обновляет имя, папку, теги и заметки существующего профиля.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileId` | string | uuid | — | **В пути URL.** ID обновляемого профиля |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `folderId` | string | uuid | *(пусто)* | Новая папка |
| `name` | string | — | *(пусто)* | Новое имя профиля |
| `notes` | string | — | *(пусто)* | Новые заметки |
| `tags` | string | — | *(пусто)* | Новые теги |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles/{profileId}?workspaceId=-1&name=NewName&notes=MyNote&tags=tag1 tag2' \
  --request PUT \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | *(пусто)* |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### DELETE Удалить профиль

```
DELETE /v1/profiles/{profileId}
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileId` | string | uuid | — | **В пути URL.** ID удаляемого профиля |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles/{profileId}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат |
|---|---|
| `200 OK` | Успех |
| `500 Error` | Внутренняя ошибка |

---

### DELETE Удалить профили массово

```
DELETE /v1/profiles/delete_bulk
```

**Описание:** Удаляет несколько профилей за один запрос. Список UUID передаётся в теле запроса (JSON-массив).

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| *(body)* | JSON array | uuid[] | — | Массив UUID профилей для удаления |

**cURL:**
```bash
curl 'http://localhost:8160/v1/profiles/delete_bulk?workspaceId=-1' \
  --request DELETE \
  --header 'Content-Type: application/json' \
  --header 'Api-Token: YOUR_SECRET_TOKEN' \
  --data '["uuid1", "uuid2"]'
```

**Ответы:**

| Код | Результат |
|---|---|
| `200 OK` | Успех |
| `500 Error` | Внутренняя ошибка |

---

## Proxies — Прокси-серверы

### GET Получить список прокси

```
GET /v1/proxies
```

**Описание:** Возвращает список прокси с поддержкой фильтрации, сортировки и пагинации.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `start` | integer | int32 | `0` | Начальный индекс |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `folderId` | string | uuid | *(пусто)* | Фильтр по папке. `null` — игнорировать |
| `id` | string | uuid | *(пусто)* | Фильтр по ID прокси. `null` — игнорировать |
| `name` | string | — | *(пусто)* | Фильтр по имени |
| `sorting` | string | — | *(пусто)* | Условие сортировки |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxies?workspaceId=-1&start=0&total=1000&folderId=&id=&name=&sorting=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "totalCount": 1,
  "items": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "folderId": "123e4567-e89b-12d3-a456-426614174000",
      "name": null,
      "proxyUri": null,
      "checkStatus": "Unknown",
      "checkStatusLastUpdateTime": null,
      "ipChangeUrl": null
    }
  ]
}
```

---

### POST Добавить прокси

```
POST /v1/proxies/create
```

**Описание:** Добавляет новый прокси-сервер.

> ⚠️ **Замечание:** Документация описывает ответ как массив UUID `["uuid"]`, однако фактически API возвращает строку `"uuid"`. Это расхождение зафиксировано при тестировании.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `name` | string | — | — | **Обязательно.** Имя прокси |
| `proxyUri` | string | — | — | **Обязательно.** URL прокси: `http://login:pass@host:port` |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `folderId` | string | uuid | *(пусто)* | ID папки (опционально) |
| `ipChangeUrl` | string | — | *(пусто)* | URL для смены IP (опционально) |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxies/create?name=MyProxy&proxyUri=http%3A%2F%2Fuser%3Apass%40host%3A8080&workspaceId=-1' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | UUID нового прокси (строка или массив) |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### PUT Изменить прокси

```
PUT /v1/proxies/{proxyId}
```

**Описание:** Изменяет конфигурацию существующего прокси. `{proxyId}` — в пути URL.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `proxyId` | string | uuid | — | **В пути URL.** ID изменяемого прокси |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `folderId` | string | uuid | *(пусто)* | Новая папка. Пусто — не изменять |
| `name` | string | — | *(пусто)* | Новое имя. `null` — не изменять |
| `proxyUri` | string | — | *(пусто)* | Новый URL прокси |
| `ipChangeUrl` | string | — | *(пусто)* | Новый URL для смены IP |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxies/{proxyId}?workspaceId=-1&name=NewName&proxyUri=http%3A%2F%2Fuser%3Apass%40host%3A9090' \
  --request PUT \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат |
|---|---|
| `200 OK` | Успех |
| `500 Error` | Внутренняя ошибка |

---

### DELETE Удалить прокси

```
DELETE /v1/proxies/{proxyId}
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `proxyId` | string | uuid | — | **В пути URL.** ID удаляемого прокси |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxies/{proxyId}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

### DELETE Удалить прокси массово

```
DELETE /v1/proxies/delete_bulk
```

**Параметры запроса:**

| Параметр | Тип | Описание |
|---|---|---|
| `workspaceId` | integer | ID рабочей области |
| *(body)* | JSON array | Массив UUID прокси для удаления |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxies/delete_bulk?workspaceId=-1' \
  --request DELETE \
  --header 'Content-Type: application/json' \
  --header 'Api-Token: YOUR_SECRET_TOKEN' \
  --data '["884d8f8d-9a4e-4b1e-9dd3-a028d3ae419b", "d24eba34-12d6-4412-ab20-80fae618c264"]'
```

---

## Proxy Folders — Папки прокси

### GET Получить список папок прокси

```
GET /v1/proxy_folders
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `start` | integer | int32 | `0` | Начальный индекс (с нуля) |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `id` | string | uuid | *(пусто)* | Фильтр по ID папки |
| `name` | string | — | *(пусто)* | Фильтр по имени |
| `sorting` | string | — | *(пусто)* | Условие сортировки |
| `location` | string (enum) | — | *(пусто)* | Тип хранилища: `Local` или `Cloud` |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxy_folders?workspaceId=-1&start=0&total=1000&id=&name=&sorting=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "totalCount": 1,
  "items": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "name": null,
      "location": "Local",
      "quantity": 1
    }
  ]
}
```

---

### POST Создать папку прокси

```
POST /v1/proxy_folders
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `name` | string | — | — | **Обязательно.** Имя папки |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `location` | string (enum) | — | `Local` | `Local` или `Cloud` |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxy_folders?name=MyProxyFolder&workspaceId=-1' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат | Тело ответа |
|---|---|---|
| `200 OK` | Успех | UUID новой папки |
| `500 Error` | Внутренняя ошибка | `{ "message": null }` |

---

### PUT Переименовать папку прокси

```
PUT /v1/proxy_folders/{proxyFolderId}
```

**Описание:** Обновляет имя папки прокси. Это единственное редактируемое свойство.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `proxyFolderId` | string | uuid | — | **В пути URL.** ID папки |
| `name` | string | — | — | Новое имя папки |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxy_folders/{proxyFolderId}?name=NewFolderName&workspaceId=-1' \
  --request PUT \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

### DELETE Удалить папку прокси

```
DELETE /v1/proxy_folders/{proxyFolderId}
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `proxyFolderId` | string | uuid | — | **В пути URL.** ID удаляемой папки |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/proxy_folders/{proxyFolderId}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

## Browser Instances — Экземпляры браузера

### GET Получить список запущенных браузеров

```
GET /v1/browser_instances
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `start` | integer | int32 | `0` | Начальный индекс |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `profileId` | string | uuid | *(пусто)* | Фильтр по ID профиля |
| `sorting` | string | — | *(пусто)* | Условие сортировки |

**cURL:**
```bash
curl 'http://localhost:8160/v1/browser_instances?workspaceId=-1&start=0&total=1000&profileId=&sorting=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "totalCount": 1,
  "items": [
    {
      "profileId": "123e4567-e89b-12d3-a456-426614174000",
      "workspaceId": 1
    }
  ]
}
```

---

### POST Запустить браузер для профиля

```
POST /v1/browser_instances/{profileId}
```

**Описание:** Запускает экземпляр браузера для указанного профиля.

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileId` | string | uuid | — | **В пути URL.** ID профиля |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/browser_instances/{profileId}?workspaceId=-1' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Ответы:**

| Код | Результат |
|---|---|
| `200 OK` | Успех |
| `500 Error` | Внутренняя ошибка |

---

### DELETE Остановить браузер профиля

```
DELETE /v1/browser_instances/{profileId}
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `profileId` | string | uuid | — | **В пути URL.** ID профиля |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/browser_instances/{profileId}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

### DELETE Остановить браузеры массово

```
DELETE /v1/browser_instances/delete_bulk
```

**Параметры запроса:**

| Параметр | Тип | Описание |
|---|---|---|
| `workspaceId` | integer | ID рабочей области |
| *(body)* | JSON array | Массив UUID профилей, чьи браузеры нужно остановить |

**cURL:**
```bash
curl 'http://localhost:8160/v1/browser_instances/delete_bulk?workspaceId=-1' \
  --request DELETE \
  --header 'Content-Type: application/json' \
  --header 'Api-Token: YOUR_SECRET_TOKEN' \
  --data '["uuid1", "uuid2"]'
```

---

## Threads — Потоки

### GET Получить список потоков

```
GET /v1/threads
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |
| `start` | integer | int32 | `0` | Начальный индекс |
| `total` | integer | int32 | `1000` | Максимальное количество результатов |
| `thread_token` | string | — | *(пусто)* | Фильтр по токену потока |
| `type` | string (enum) | — | *(пусто)* | Тип токена: `Manual`, `BrowserInstance` |
| `sorting` | string | — | *(пусто)* | Условие сортировки |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads?workspaceId=-1&start=0&total=1000&thread_token=&type=&sorting=' \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "totalCount": 1,
  "items": [
    {
      "workspaceId": 1,
      "threadToken": "some-thread-token",
      "type": "Manual",
      "createdAt": "2025-07-25T09:34:29.768Z"
    }
  ]
}
```

---

### POST Создать поток

```
POST /v1/threads/create
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/create?workspaceId=-1' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
{
  "workspaceId": 1,
  "threadToken": "some-thread-token",
  "type": "Manual",
  "createdAt": "2025-07-25T09:34:29.768Z"
}
```

---

### POST Создать потоки массово

```
POST /v1/threads/create_bulk
```

**Параметры запроса:**

| Параметр | Тип | Формат | По умолчанию | Описание |
|---|---|---|---|---|
| `count` | integer | int32 | — | **Обязательно.** Количество потоков |
| `workspaceId` | integer | int64 | `-1` | ID рабочей области |

> ⚠️ **Замечание:** На серверах с ограниченным лицензионным лимитом потоков этот эндпоинт может вернуть `500 "Failed to create execution thread"`.

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/create_bulk?count=5&workspaceId=-1' \
  --request POST \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

**Пример ответа 200 OK:**
```json
[
  {
    "workspaceId": 1,
    "threadToken": "token-1",
    "type": "Manual",
    "createdAt": "2025-07-25T09:34:29.768Z"
  }
]
```

---

### PUT Обновить поток (продлить)

```
PUT /v1/threads/use/{threadToken}
```

**Описание:** Обновляет время жизни потока, чтобы он не «протух».

**Параметры запроса:**

| Параметр | Тип | По умолчанию | Описание |
|---|---|---|---|
| `threadToken` | string | — | **В пути URL.** Токен потока |
| `workspaceId` | integer | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/use/{threadToken}?workspaceId=-1' \
  --request PUT \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

### PUT Обновить потоки массово

```
PUT /v1/threads/use_bulk
```

**Параметры запроса:**

| Параметр | Тип | Описание |
|---|---|---|
| `workspaceId` | integer | ID рабочей области |
| *(body)* | JSON array | Массив токенов потоков для обновления |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/use_bulk?workspaceId=-1' \
  --request PUT \
  --header 'Content-Type: application/json' \
  --header 'Api-Token: YOUR_SECRET_TOKEN' \
  --data '["threadToken1", "threadToken2"]'
```

---

### DELETE Освободить поток

```
DELETE /v1/threads/{threadToken}
```

**Параметры запроса:**

| Параметр | Тип | По умолчанию | Описание |
|---|---|---|---|
| `threadToken` | string | — | **В пути URL.** Токен потока |
| `workspaceId` | integer | `-1` | ID рабочей области |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/{threadToken}?workspaceId=-1' \
  --request DELETE \
  --header 'Api-Token: YOUR_SECRET_TOKEN'
```

---

### DELETE Освободить потоки массово

```
DELETE /v1/threads/delete_bulk
```

**Параметры запроса:**

| Параметр | Тип | Описание |
|---|---|---|
| `workspaceId` | integer | ID рабочей области |
| *(body)* | JSON array | Массив токенов потоков для удаления |

**cURL:**
```bash
curl 'http://localhost:8160/v1/threads/delete_bulk?workspaceId=-1' \
  --request DELETE \
  --header 'Content-Type: application/json' \
  --header 'Api-Token: YOUR_SECRET_TOKEN' \
  --data '["threadToken1", "threadToken2"]'
```

---

## Допустимые значения параметров

### Разрешения экрана (`screen`)

| Значение | Разрешение |
|---|---|
| `auto` | Из fingerprint |
| `ignore` | Системное |
| `SVGA` | 800×600 |
| `XGA` | 1024×768 |
| `HD` | 1280×720 |
| `WXGA+` | 1280×800 |
| `SXGA` | 1280×1024 |
| `WXGA HD` | 1366×768 |
| `WSXGA` | 1440×900 |
| `HD+` | 1600×900 |
| `WSXGA+` | 1680×1050 |
| `FHD` | 1920×1080 |
| `WUXGA` | 1920×1200 |
| `WQHD` | 2560×1440 |
| `4K UHD-1` | 3840×2160 |
| `5K` | 5120×2880 |
| `8K UHD-2` | 7680×4320 |

> Полный список: `SVGA`, `0.69M3`, `0.59M9`, `WSVGA`, `0.66MA`, `XGA`, `1152×648`, `XGA+`, `HD`, `WXGA`, `WXGA+`, `SXGA-`, `SXGA`, `1360×768`, `WXGA HD`, `SXGA+`, `WSXGA`, `1.56M3`, `1536×864`, `HD+`, `UXGA`, `WSXGA+`, `1832×1392`, `FHD`, `WUXGA`, `2.76M3`, `QWXGA`, `QXGA`, `3.32MA`, `WQHD`, `WQXGA`, `QSXGA`, `5.18MA`, `4K UHD-1`, `9.44M9`, `5K`, `8K UHD-2`

### CPU (`cpu`)

`auto` | `ignore` | `2/4` | `4/8` | `6/12` | `8/16` | `10/20` | `12/24` | `14/28` | `16/32` | `32/64` | `64/128`

### Memory (`memory`)

`auto` | `ignore` | `2` | `4` | `8` | `16` | `32` | `64` | `128`

### Language (`language`)

| Значение | Язык |
|---|---|
| `auto` | Из fingerprint |
| `ignore` | Системный |
| `ru` | Русский |
| `en-US` | Английский (США) |
| `de` | Немецкий |
| `fr` | Французский |
| `es` | Испанский |
| `en-GB` | Английский (Великобритания) |

### WebRTC (`webRtc`)

`Emulate` — из fingerprint | `Real` — системный | `Hide` — отключить

### DomRect (`domRect`)

`Ignore` — отключить | `Noise` — шумовое искажение

---

## Сводная таблица эндпоинтов

| Метод | Эндпоинт | Описание |
|---|---|---|
| `GET` | `/v1/workspaces` | Список рабочих областей |
| `GET` | `/v1/profile_folders` | Список папок профилей |
| `POST` | `/v1/profile_folders` | Создать папку профилей |
| `PUT` | `/v1/profile_folders/{id}` | Переименовать папку профилей |
| `DELETE` | `/v1/profile_folders/{id}` | Удалить папку профилей |
| `GET` | `/v1/profiles` | Список профилей |
| `POST` | `/v1/profiles/create` | Создать профиль |
| `POST` | `/v1/profiles/create_bulk` | Создать профили массово |
| `PUT` | `/v1/profiles/{id}` | Обновить профиль |
| `DELETE` | `/v1/profiles/{id}` | Удалить профиль |
| `DELETE` | `/v1/profiles/delete_bulk` | Удалить профили массово |
| `GET` | `/v1/proxies` | Список прокси |
| `POST` | `/v1/proxies/create` | Добавить прокси |
| `PUT` | `/v1/proxies/{id}` | Изменить прокси |
| `DELETE` | `/v1/proxies/{id}` | Удалить прокси |
| `DELETE` | `/v1/proxies/delete_bulk` | Удалить прокси массово |
| `GET` | `/v1/proxy_folders` | Список папок прокси |
| `POST` | `/v1/proxy_folders` | Создать папку прокси |
| `PUT` | `/v1/proxy_folders/{id}` | Переименовать папку прокси |
| `DELETE` | `/v1/proxy_folders/{id}` | Удалить папку прокси |
| `GET` | `/v1/browser_instances` | Список запущенных браузеров |
| `POST` | `/v1/browser_instances/{profileId}` | Запустить браузер |
| `DELETE` | `/v1/browser_instances/{profileId}` | Остановить браузер |
| `DELETE` | `/v1/browser_instances/delete_bulk` | Остановить браузеры массово |
| `GET` | `/v1/threads` | Список потоков |
| `POST` | `/v1/threads/create` | Создать поток |
| `POST` | `/v1/threads/create_bulk` | Создать потоки массово |
| `PUT` | `/v1/threads/use/{token}` | Обновить поток |
| `PUT` | `/v1/threads/use_bulk` | Обновить потоки массово |
| `DELETE` | `/v1/threads/{token}` | Освободить поток |
| `DELETE` | `/v1/threads/delete_bulk` | Освободить потоки массово |
