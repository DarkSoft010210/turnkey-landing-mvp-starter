# Стык — лендинг мебельной мастерской

[Открыть сайт](https://darksoft010210.github.io/turnkey-landing-mvp-starter/) · [Перейти к конструктору](https://darksoft010210.github.io/turnkey-landing-mvp-starter/#design) · [Небольшой стеллаж со сборкой](https://darksoft010210.github.io/turnkey-landing-mvp-starter/?size=2x3&finish=clay&doors=A1,B1,B3&assembly=1#design) · [English](#english)

Покупатель знает ширину стены, но ещё не выбрал наполнение. Он собирает стеллаж на сайте и сразу видит размеры и цену. Ссылку можно открыть на другом устройстве, а смету скачать или распечатать.

[![Мебельная мастерская «Стык». Стеллаж 162 × 120 см в интерьере](docs/workshop.png)](https://darksoft010210.github.io/turnkey-landing-mvp-starter/)

Мастерская и прайс вымышлены. Все предметы в интерьере собраны в Blender из геометрических примитивов и процедурных материалов. В галерее три заранее отрисованных ракурса. Отдельная интерактивная схема показывает выбранную конфигурацию спереди.

## Что проверить

Откройте [пример шириной 82 см](https://darksoft010210.github.io/turnkey-landing-mvp-starter/?size=2x3&finish=clay&doors=A1,B1,B3&assembly=1#design). В нём три дверцы цвета «Глина» и сборка. Сумма 24 490 ₽. Уберите верхнюю дверцу B3 и проверьте, что цена снизилась до 22 440 ₽.

Нажмите «Посмотреть смету». В ней есть [схема с координатами](docs/estimate.png), цена за единицу, количество деталей и общая сумма. Ячейки нумеруются слева направо и снизу вверх. При уменьшении стеллажа дверцы, которые всё ещё помещаются, остаются на своих местах.

Смету можно распечатать и через меню браузера, даже если окно расчёта закрыто. В печатную версию попадает текущий вариант стеллажа без контактных данных.

[![Конструктор стеллажа с выбором габаритов и положения дверец](docs/configurator.png)](https://darksoft010210.github.io/turnkey-landing-mvp-starter/#design)

## Что происходит с заявкой

На GitHub Pages смета рассчитывается в браузере. В ссылке только размеры в модулях, цвет, список закрытых ячеек и выбор сборки. Страница не собирает контакты, не отправляет заказ и не принимает оплату.

Локальная версия добавляет форму с тестовыми данными. [FastAPI](src/server.py) проверяет конфигурацию и повторно считает сумму по [прайсу](docs/pricing.json). Если цена или редакция прайса изменилась, новая заявка не записывается. При повторной отправке одной заявки возвращается её прежний номер. В базе сохраняется смета на момент оформления.

## Запуск локальной версии

В корне репозитория в виртуальном окружении Python 3.11+ выполните

```bash
python -m pip install -r requirements-dev.txt
python -m uvicorn src.server:app --host 127.0.0.1 --port 8000
```

[Откройте конструктор](http://127.0.0.1:8000/#design), выберите смету и сохраните заявку с вымышленным адресом `buyer@example.test`. Если ответ потерялся, повторите отправку в этой же вкладке. Для последней сметы с теми же контактами сохранится прежний номер. Выбор той же ширины или лишние пробелы по краям адреса не создают новую заявку. После перезагрузки страницы идентификатор попытки теряется.

Для выгрузки заявок в CSV запустите в другом терминале

```bash
python -m src.export --output data/requests.csv
```

Укажите новое имя файла для следующего экспорта. База `data/workshop.sqlite3` и выгрузка находятся вне каталога публичных файлов. Список контактов не выдаётся через API. В демонстрации нет кабинета менеджера, интеграции с CRM и реального производства. Для рабочего запуска нужны приватный доступ к выгрузке и согласованные правила хранения данных.

## Проверки

```bash
python -m pytest -q
node --test tests/quote.test.mjs
python tests/check_parity.py
```

[Python-тесты](tests/test_workshop.py) проверяют итог сметы, изменение прайса, повторные запросы из независимых соединений и экспорт. [Тесты JavaScript](tests/quote.test.mjs) проверяют размещение дверец и восстановление конфигурации по ссылке. Нужен Node.js 20+ без npm-зависимостей.

[Сверка с сервером](tests/check_parity.py) сравнивает 1 272 варианта. Для каждой комбинации размеров, цвета, сборки и числа дверец она открывает сохранённую конфигурацию и сверяет с Python размеры и каждую строку сметы. Расположение дверец для каждого количества выбрано одно.

[Проверка в браузере](tests/browser_flow.py) имитирует обрыв связи сразу после сохранения в SQLite. При повторной отправке тот же заказ должен попасть в CSV один раз. После изменения условий сборки появится вторая строка. Тест использует временную базу и вымышленные контакты.

```bash
python -m pip install playwright
python -m playwright install chromium
python tests/browser_flow.py
```

Для установленного браузера на базе Chromium можно указать путь к нему в переменной окружения `BROWSER_EXECUTABLE` и пропустить установку Chromium.

После запуска сервера по адресу `/legacy` доступен прежний пример расчёта услуг. Его тестовые суммы не используются в мастерской. Маршруты `/api/quote` и `/api/leads` относятся к этому примеру и хранят данные в памяти.

## Рендер интерьера

Готовые WebP уже входят в сайт. Для повторного рендера используйте отдельное окружение с Python 3.13 и `bpy==5.3.1`.

```bash
python scenes/shelving.py --view room --finish moss --out renders
python scenes/shelving.py --view detail --finish clay --width 1080 --samples 36 --out renders
python scenes/shelving.py --view side --finish chalk --width 1120 --samples 40 --out renders
```

[Исходник сцены](scenes/shelving.py) · [Геометрия и свет](scenes/stage.py) · [Лицензия шрифта Lora](docs/fonts/OFL.txt)

## English

[Try the shelf configurator](https://darksoft010210.github.io/turnkey-landing-mvp-starter/?size=2x3&finish=clay&doors=A1,B1,B3&assembly=1#design). Choose the size and finish, toggle individual doors, then save an itemised quote or share the configuration by URL. The public demo runs in the browser. The optional FastAPI version checks the quote against its own price list, stores requests in SQLite and handles retries without creating duplicate records. The workshop is fictional. Original Blender scenes and rendered product views are included.
