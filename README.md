# Saleor Brownfield · оснастка SDVG

Исследование проверяет, какие архитектурные связи, кандидатные бизнес-правила, противоречия и пробелы SDVG самостоятельно извлекает из Saleor и сколько стоит обновить результат. На этапе подготовки выполнены проверка исходников, проверка Git-идентичности через SDVG и калибровка команд графа на нейтральном примере. Оценочный прогон ожидает независимой фиксации границ и критериев.

## Источники и границы

Основной срез — стабильный патч-релиз Saleor **3.22.77**. Предыдущий патч **3.22.76** образует небольшую реальную пару для обновления карты. Исследование использует релизные деревья и их встроенные материалы. [Релиз 3.22.77](https://github.com/saleor/saleor/releases/tag/3.22.77) · [Релиз 3.22.76](https://github.com/saleor/saleor/releases/tag/3.22.76)

| Срез | Commit | Tree |
|---|---|---|
| 3.22.77 | `af251f8bfa4bbda590854df0939a93cf27b250e8` | `79b5189ef88b997c698c0abf855cf1ef906fbf25` |
| 3.22.76 | `23ad375557cce743d89228e5ea5d02bae8364fda` | `93ee2426ca1cc979cee1f1fe312fdccfb6aef2b3` |

Upstream — `https://github.com/saleor/saleor`. Лицензия ядра BSD-3-Clause, файл LICENSE имеет одинаковый Git blob в обоих срезах. Основной срез содержит 4 540 объектов файлового дерева (58 387 825 байт содержимого), включая Python/Django, GraphQL-схему, тесты, миграции как текст, документацию и конфигурацию. Анализ использует только файлы из Git. Внешние приложения, системы, данные и незакреплённая внешняя документация учитываются как границы. [Лицензия](https://github.com/saleor/saleor/blob/af251f8bfa4bbda590854df0939a93cf27b250e8/LICENSE)

SDVG **0.7.1**, commit `81f32bc881fb202eccca82f9182756c19006e79c`, tree `a9851c9ad7b254d4e6deb0fa204f8f7bae172726`. Это ревизия, разобранная в предшествующем handoff Medusa. Локально проверены её checkout, сборка и CLI. [Исходники SDVG](https://github.com/Davidmasle/sdvg/tree/81f32bc881fb202eccca82f9182756c19006e79c)

## Задание оператору

1. Постройте обзор всего среза. Покажите основные подсистемы, входы GraphQL, хранилища, события и внешние границы. Для каждого существенного утверждения сохраните происхождение и ограничения покрытия.
2. Углубитесь в один публично зафиксированный сценарий. Предложенная вертикаль — **резервирование запасов и переход заказа при завершении checkout**. Проведите цепочку от GraphQL и условий доступа до правил, изменений состояния, записи в хранилище, наблюдаемого внешнего эффекта и тестовых ожиданий. Покажите подтверждение каждого звена, противоречия и пробелы. Окончательный сценарий и его границы выдаёт оценщик.
3. Оформите результат по [формату](formats/README.md). Группируйте доказательства по типу источника и сохраняйте реальное авторство выводов. Правила остаются `DRAFT_ONLY/REVIEW_REQUIRED`.

## Локальное воспроизведение

Требуются Linux, Git, Bash, bubblewrap с доступными пространствами имён, GNU time и Python 3.12+. Проверка выполнена на Ubuntu x86_64 с Python 3.14.4. Для закреплённого upstream SDVG могут требоваться права чтения. Для этого экземпляра уже подготовлены соседние каталоги `../saleor-sdvg-source`, `../saleor-sdvg-reference-git`, `../saleor-sdvg-engine`, `../saleor-sdvg-venv` и `../saleor-sdvg-wheels`.

На другом хосте подготовьте два чистых checkout, каждый со своей `.git`, без Git alternates и дополнительных файлов. Для обновления основной checkout должен содержать оба коммита и историю между ними. Для локальной проверки shallow-история основного checkout дополнена до подтверждённого родства срезов. Перед оценкой обновления оценщик фиксирует достаточность истории и проверяет `git merge-base --is-ancestor <reference> <primary>`. Для независимо закреплённых деревьев допустимо сравнение содержимого, а вывод о происхождении требует истории.

```bash
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
git clone --no-checkout https://github.com/saleor/saleor.git ../saleor-sdvg-source
git clone --no-checkout ../saleor-sdvg-source ../saleor-sdvg-reference-git
git -C ../saleor-sdvg-source -c core.hooksPath=/dev/null checkout --detach af251f8bfa4bbda590854df0939a93cf27b250e8
git -C ../saleor-sdvg-reference-git -c core.hooksPath=/dev/null checkout --detach 23ad375557cce743d89228e5ea5d02bae8364fda

git clone --no-checkout git@github.com:Davidmasle/sdvg.git ../saleor-sdvg-engine
git -C ../saleor-sdvg-engine -c core.hooksPath=/dev/null checkout --detach 81f32bc881fb202eccca82f9182756c19006e79c
```

Соберите SDVG из чистого checkout. Для оценки сохраните журнал сборки, хеш wheel, хеш `uv.lock`, точные зависимости и подтверждение соответствия установленного пакета исходникам. Версия пакета сама по себе допускается только как часть идентичности. Пример для локальной калибровки с версиями runtime-зависимостей из `uv.lock`:

```bash
python3 -m venv "$(realpath -m ../saleor-sdvg-venv)"
../saleor-sdvg-venv/bin/python -m pip wheel --no-deps --wheel-dir ../saleor-sdvg-wheels ../saleor-sdvg-engine
../saleor-sdvg-venv/bin/python -m pip install ../saleor-sdvg-wheels/sdvg-0.7.1-py3-none-any.whl \
    cryptography==46.0.7 cffi==2.1.1 pycparser==3.12
```

```bash
scripts/run preflight ../saleor-sdvg-engine ../saleor-sdvg-venv \
    ../saleor-sdvg-wheels/sdvg-0.7.1-py3-none-any.whl
scripts/run smoke ../saleor-sdvg-engine ../saleor-sdvg-venv
scripts/run snapshot ../saleor-sdvg-engine ../saleor-sdvg-venv ../saleor-sdvg-source ../saleor-sdvg-reference-git
```

`smoke` создаёт два локальных коммита маленького Python-примера, строит два независимых графа, загружает их и проверяет путь обновления. `snapshot` выполняет ограниченный штатный `sdvg analyze` на Saleor и сверяет commit/tree и clean checkout. Для дополнительной проверки содержимого пригоден `scripts/source.py`. Он вычисляет Git tree по байтам, имени и режиму каждого файла в экспорте **без** `.git`.

```bash
sha=af251f8bfa4bbda590854df0939a93cf27b250e8
git -C ../saleor-sdvg-source archive --format=tar.gz --prefix="saleor-$sha/" "$sha" > /tmp/saleor-primary.tar.gz
python3 scripts/source.py materialize primary ../saleor-export --archive /tmp/saleor-primary.tar.gz
python3 scripts/source.py verify primary ../saleor-export
```

## Оценочный прогон и передача

[Процедура оценивания](EVALUATION.md) задаёт разделение ролей, метрики, пороги и передачу. После утверждения публичной квитанции и настройки ресурсного контура:

```bash
scripts/run graph ../saleor-sdvg-engine ../saleor-sdvg-venv \
    ../saleor-sdvg-source ../saleor-sdvg-reference-git /path/to/public-freeze.json \
    ../saleor-sdvg-wheels/sdvg-0.7.1-py3-none-any.whl
```

До запуска CLI runner сверяет SHA-256 переданного wheel с манифестом и побайтово проверяет установленный пакет SDVG в изолированной среде. Зависимости регистрируются в `packages.stdout` и сверяются оценщиком с утверждённым окружением. Runner запускает структурный Python-анализ штатной командой `graph build` дважды с чистыми хранилищами, затем `graph load` и, по разрешённому плану, `graph update/query`. Флаг `--expect-commit` привязывает граф к checkout HEAD. Один и тот же `--ref snapshot` служит указателем версии графа. Синтетические компоненты, требования и mapping-файлы в команды не подаются. Код выхода 4 сохраняется как результат с неполным покрытием. Проверяйте содержимое envelope, диагностику и границы графа. Команды и журналы в `runs/` закрыты от VCS и запечатаны SHA-256. Сводные журналы подготовки находятся в [evidence](evidence/README.md).

Этот treatment даёт структурные наблюдения Python и анализ производного графа. Семантическое восстановление цепочки Django/GraphQL, разрешений, эффектов, продуктовых правил и конфликтов требует отдельного, воспроизводимого SDVG-механизма, подтверждённого до соответствующей оценки. Доступный structural treatment можно оценить по предварительно ограниченным стратам. Ручная карта оператора учитывается с отдельным происхождением.

SDVG запускается с пустой средой, отдельным сетевым пространством, readonly-монтированием источника, отдельным writable store и таймаутами. Общий ресурсный предел CPU/RAM/диска задаёт независимый владелец среды. При согласовании оператор и оценщик фиксируют лимиты, версию treatment, реальный отказ в доступе к эталону и условия egress. Исполнение Saleor, миграций и тестов, внешняя отправка исходников, изменения upstream и публикация стенда требуют отдельного согласования.
