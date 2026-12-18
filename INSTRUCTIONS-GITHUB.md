# Инструкция: публикация tarelgo-standards на GitHub

Репозиторий подготовлен как чистый код (без патчей) и готов к публикации
«как есть». Ниже — пошаговый порядок публикации.

## 1. Создать репозиторий на GitHub

- Организация/владелец: **TarelGo**, имя: **tarelgo-standards**
- Видимость: **Public**
- Description (одной строкой):

  ```
  Open standards by TarelGo: trails, connects, profiles (TGS-1..3) + signed skill packs, agent doors, ingest webhooks (TGS-4..6)
  ```

- Topics: `standards`, `ai-agents`, `specification`, `tarelgo`,
  `skill-pack`, `oauth`, `webhooks`, `ed25519`, `action-trees`,
  `json-schema`
- НЕ инициализировать GitHub-ными README/LICENSE — всё уже в репозитории.

## 2. Запубликовать код

```bash
cd tarelgo-standards
git remote add origin git@github.com:TarelGo/tarelgo-standards.git
git push -u origin main
```

## 3. Настройки репозитория

- Settings → Branches → Add rule для `main`:
  - Require a pull request before merging — можно НЕ включать (стандарты
    ведёт стюард), но **обязательно** запретить force-push и удаление ветки;
  - включить Require signed commits, если команда подписывает коммиты.
- Settings → General → поставьте галочки: Issues, Wiki выключить, Discussions
  включить (удобно для adopters).
- About → Website: https://tarelgo.com

## 4. Релиз

```bash
git tag -a v1.1.0 -m "TarelGo Standards 1.1.0 — wave 2 (TGS-4/5/6)"
git push origin v1.1.0
```

GitHub → Releases → Draft a new release из тега `v1.1.0`, заголовок
«TarelGo Standards 1.1.0 — wave 2 (TGS-4/5/6)», в описание скопировать
секцию 1.1.0 из CHANGELOG.md.

## 5. Обратные ссылки из tarelgo-aia

В tarelgo-aia README/CHANGELOG уже упомянуты TGS-4/5/6 и этот репозиторий
(коммит «Standards conformance: TGS-5 discovery door + docs»). После
публикации проверить, что ссылки в `README.md` и `docs/` указывают на
https://github.com/TarelGo/tarelgo-standards .

## 6. Дальнейшее

- Новые стандарты: только через PR по GOVERNANCE.md (issue → PR → стюард).
- Чужие реализации: добавляются в таблицу Implementations в README.md и в
  registry/formats.yaml одним PR.
