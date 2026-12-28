# Pressgram iOS: исходники и сборка

Базовая версия — [Element X iOS 26.12.3](https://github.com/element-hq/element-x-ios/tree/b6336ef4a19c1129b2716c76dc913fb35d3057bc), Matrix Rust SDK `26.12.17`. Ветка предназначена для разработки. Основное приложение, служба уведомлений и расширение «Поделиться» собираются вместе.

## Сравнение с Element X

```bash
bash ci_scripts/verify_source.sh
git diff b6336ef4a19c1129b2716c76dc913fb35d3057bc HEAD
```

Первая команда проверяет хеш дерева Element и показывает перечень отличий. Изменения в `ElementX/Sources`, кроме `AppSettings.swift`, в исходниках расширений или зафиксированных версиях пакетов остановят проверку. Вторая команда показывает полный diff, в том числе параметры сборки, ресурсы и `AppSettings.swift`. Список проверяемых путей открыт в самом скрипте.

С Linux или macOS можно дополнительно выполнить `python3 ci_scripts/verify_dependencies.py` (Python 3.11+). Команда сверяет ревизии пакетов, SHA-256 архивов Matrix SDK, Matrix RTC и редактора, наличие библиотек ARM64 для устройства и симулятора. При первом запуске загружается около 100 МиБ с GitHub. Для повторной проверки без сети добавьте `--offline`. Это проверка исходных зависимостей до компиляции приложения.

На Linux со Swift 6.4.2 и XcodeGen 2.49.1 в `PATH` выполните `python3 ci_scripts/check_sources.py`. Скрипт заново создаёт проект во временном каталоге, проверяет соответствие файлов YAML готовому проекту и синтаксис Swift для обоих вариантов. Для проверки типов и запуска приложения нужен SDK Apple.

## Изменения в приложении

| | Debug | Release |
|---|---|---|
| Название | Pressgram Dev | Pressgram |
| Bundle ID | `im.pgram.ios.debug` | `im.pgram.ios` |
| App Group | `group.im.pgram.ios.debug` | `group.im.pgram.ios` |
| Сервер | `x.pgram.im` | `pgram.im` |
| Возврат из MAS | `im.pgram.ios.debug:/oauth/callback` | `https://pgram.im/oauth/ios/im.pgram.ios` |

У каждого варианта собственные `.nse` и `.shareextension`. Общие с Element Classic контейнеры и группы Keychain исключены. Доступен вход в существующий аккаунт на сервере своего варианта, включая QR. Не настроены ключи аналитики PostHog, Sentry, отправка отчётов и ключ карт. Зависимости upstream остаются в проекте. Для уведомлений указан `https://push.pgram.im/_matrix/push/v1/notify`; реальная доставка требует Apple Push Notification service и серверного шлюза с соответствующим топиком.

Шифрование зависит от комнаты. На `x.pgram.im` поддерживается E2EE. На `pgram.im` сквозное шифрование отключено на сервере, переписка доступна серверу. Проверка исходников не проверяет обработку информации серверами. Для проверки двоичного файла необходимо знать его происхождение и ревизию сборки.

## Сборка без ключей магазинов

Среда — macOS arm64, Xcode 27.2, iOS Simulator 27.2 с iPhone 17, Git LFS и Python 3. Используются только открытые компоненты. Не включайте приватный подмодуль `Enterprise`.

```bash
bash ci_scripts/pressgram.sh simulator
bash ci_scripts/pressgram.sh device
```

Скрипт получает медиа для Debug, проверяет XcodeGen 2.49.1, генерирует проект из YAML. Режим `simulator` запускает выбранные тесты, проверяет метаданные приложения и расширений, загружает приложение в симулятор, сохраняет снимок и архив в `build/pressgram/simulator/`. Режим `device` компилирует Release для iPhone без подписи. Такой результат не устанавливается на устройство.

Для первой проверки без своего Mac предусмотрен [GitHub Actions](../.github/workflows/pressgram-build.yml). Сборки симулятора не являются IPA. Сценарий не публикует приложение, не отправляет данные в App Store Connect и не запрашивает ключи Apple.
