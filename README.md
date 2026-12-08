# Визуализатор зависимостей Maven

Практическая работа № 2, вариант 18: CLI-программа на Python для чтения POM,
построения графа зависимостей и вывода Graphviz DOT.

## Возможности

- Параметры командной строки и проверка некорректного ввода.
- Получение Maven metadata и POM по HTTP(S) средствами стандартной библиотеки.
- Чтение прямых зависимостей, некоторых свойств, родительских POM и BOM.
- Построение графа итеративным DFS, ограничение глубины, циклы.
- Тестовый репозиторий в JSON и поиск обратных зависимостей в нём.
- Graphviz DOT в стандартном выводе и опциональное ASCII-дерево в stderr.
- Юнит- и CLI-тесты без доступа в интернет.

## Важно: ограничения реализации

Это учебная реализация, **не полная замена Maven**. Она не вычисляет полностью
эффективную модель: не поддерживает Maven profiles, exclusions, полное
сопоставление типов и классификаторов, разрешение конфликтов версий Maven,
диапазоны версий и снапшоты с timestamp. Механизмы наследования, свойств и BOM
поддерживаются частично. Когда версия не разрешается или записана как диапазон,
программа сообщает об ошибке вместо угадывания. Возможны иные расхождения.

Граф Maven включает зависимости `compile` и `runtime`, исключая `optional`;
другие scope отбрасываются. Результат не равен автоматически Maven
`dependency:tree`, где политика scope и обработка опциональности могут
отличаться. Для реального сравнения нужно учитывать эти различия.

Поиск обратных зависимостей реализован для полного тестового JSON. Обычный
Maven-репозиторий не даёт универсального списка всех артефактов и их обратных
зависимостей через POM, поэтому `--reverse` для URL выдаёт понятную ошибку.

На машине подготовки не были доступны Maven и интернет: сравнение с реальным
Maven и работу с реальным репозиторием **ещё необходимо выполнить вручную**.
Результаты такого сравнения в этом README не выдуманы.

## Требования и запуск

- Python 3.9 или новее; дополнительных пакетов Python не нужно.
- Для работы с реальным репозиторием нужен интернет.
- Graphviz нужен только для преобразования DOT в картинку, но не для программы.

В Linux/macOS:

```bash
./run.sh --help
```

В любой системе из корня проекта:

```bash
python -m src --help
```

В Linux вместо `python` может понадобиться `python3`.

## Параметры

| Параметр | Назначение |
| --- | --- |
| `--package` | `groupId:artifactId` в Maven или имя вроде `A` в тесте |
| `--repository` | URL Maven-репозитория или путь к JSON-файлу |
| `--test` | Включить тестовый JSON-репозиторий |
| `--max-depth` | Максимальная глубина, по умолчанию 3; корень имеет глубину 0 |
| `--ascii` | Напечатать ASCII-дерево в stderr вместе с DOT в stdout |
| `--version` | Необязательная точная версия корневого Maven-пакета |
| `--reverse` | Обход обратных зависимостей в тестовом репозитории |
| `--stage` | Этап 1–5; по умолчанию 5 |

Если версия корня не указана, читаются поля `release` или `latest` из
`maven-metadata.xml`. В тестовом режиме имена состоят из заглавных латинских
букв, все упомянутые пакеты должны быть описаны в файле.

## Демонстрация этапов

### Этап 1: конфигурация и обработка ошибок

```bash
python -m src --stage 1 --test --package A \
  --repository examples/test-repository.json --max-depth 2 --ascii
```

Примеры ошибок: отрицательная глубина, неверное имя и несуществующий файл:

```bash
python -m src --stage 1 --test --package A \
  --repository examples/test-repository.json --max-depth -1
python -m src --stage 1 --test --package abc \
  --repository examples/test-repository.json
python -m src --stage 1 --test --package A --repository missing.json
```

Для обычного режима некорректны, например, `--package wrong` и
`--repository not-a-url`. Неизвестные опции и отсутствующие обязательные
аргументы обрабатываются `argparse` с сообщением и ненулевым кодом.

### Этап 2: прямые зависимости

```bash
python -m src --stage 2 --test --package A \
  --repository examples/test-repository.json

python -m src --stage 2 --package junit:junit --version 4.13.2 \
  --repository https://repo.maven.apache.org/maven2
```

Для Maven на втором этапе печатаются все прочитанные прямые зависимости с
их `scope` и признаком `optional`. Для получения данных Maven не вызывается.

### Этап 3: DFS и глубина

```bash
python -m src --stage 3 --test --package A \
  --repository examples/test-repository.json --max-depth 2

python -m src --stage 3 --test --package A \
  --repository examples/test-repository.json --max-depth 3
```

В примере есть цикл `A → B → D → A` и общий узел `D` у `B` и `C`.
Алгоритм использует стек, а не рекурсию. Он повторно раскрывает вершину,
если она найдена по более короткому пути: это важно при ограничении глубины.

### Этап 4: обратные зависимости

```bash
python -m src --stage 4 --test --package A \
  --repository examples/test-repository.json --max-depth 1
```

Ожидаемый фрагмент: `A: D, F`. Именно `D` и `F` напрямую зависят от `A`.
Для транзитивных обратных зависимостей увеличьте глубину. Ещё один пример:

```bash
python -m src --stage 4 --test --package E \
  --repository examples/test-repository.json --max-depth 2
```

### Этап 5: Graphviz и ASCII

```bash
python -m src --test --package A --repository examples/test-repository.json \
  --max-depth 3 --ascii
```

DOT выводится в stdout, дерево в stderr, поэтому их можно разделить:

```bash
python -m src --test --package A --repository examples/test-repository.json \
  --max-depth 3 --ascii > graph.dot
```

Опционально получить картинку командой `dot -Tsvg graph.dot -o graph.svg`.
Файлы `*.dot` и изображения не включаются в Git-репозиторий.

### Три проверенных примера тестовой визуализации

```bash
python -m src --test --package A --repository examples/test-repository.json --max-depth 1
python -m src --test --package C --repository examples/test-repository.json --max-depth 1
python -m src --test --package F --repository examples/test-repository.json --max-depth 1
```

Рёбра этих графов: `A → B, C`; `C → D, E`; `F → A, E`. Сгенерированный DOT
для каждого примера дополнительно проверен локальной командой Graphviz `dot`.
Для настоящих Maven-пакетов используйте, например, отдельный вызов:

```bash
python -m src --package junit:junit --version 4.13.2 \
  --repository https://repo.maven.apache.org/maven2 --max-depth 1
```

Аналогично можно попробовать `org.hamcrest:hamcrest-core` версии `1.3` и
`org.apache.commons:commons-lang3` версии `3.12.0`. Это команды для ручной
проверки; их выполнение на реальном репозитории здесь не подтверждено.

## Как выполнить сравнение с Maven

Нужны установленный Maven и интернет. Во временной пустой папке создайте
`pom.xml`:

```xml
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>demo</groupId><artifactId>comparison</artifactId>
  <version>1.0</version>
  <dependencies><dependency>
    <groupId>junit</groupId><artifactId>junit</artifactId>
    <version>4.13.2</version>
  </dependency></dependencies>
</project>
```

Либо используйте готовый `examples/maven-comparison-pom.xml` из проекта:

```bash
mvn -f examples/maven-comparison-pom.xml dependency:tree
```

В папке со своим `pom.xml` выполните `mvn dependency:tree`. В проекте программы выполните
команду для `junit:junit` из предыдущего раздела и сопоставьте зависимости
`junit` с веткой `junit` в выводе Maven. Аналогично повторите для двух других
пакетов, изменив координаты в POM и команде программы. Учитывайте глубину,
включённые scope, optional и другие ограничения выше. Запишите **реально
полученные** результаты и причины расхождений перед сдачей.

## Тесты

```bash
python -m unittest discover -s tests -v
```

Тесты включают обработку ошибок аргументов, POM и управление версиями на
локальных XML-фикстурах, DFS с циклом и общими узлами, глубину, обратные
зависимости, DOT, ASCII и запуск CLI. Данные сети тестами не запрашиваются.

## Оформление и сдача

1. Ознакомьтесь с кодом и запустите тесты и примеры.
2. Выполните сравнение с Maven и дополните этот README результатами.
3. Убедитесь, что репозиторий содержит `src`, `tests`, `.gitignore`, README и
   `run.sh`; не добавляйте архив проекта или сгенерированные картинки в Git.
4. Опубликуйте репозиторий на разрешённом git-хостинге.
5. Откройте опубликованный README в браузере, выберите «Печать → Сохранить
   как PDF». В СДО загрузите этот PDF и ссылку на публичный репозиторий.
6. Подготовьтесь показать и объяснить каждый этап на семинаре.

## Результаты проверки

На Windows проверены 21 автоматический тест и три пакета Maven:
junit:junit:4.13.2, org.hamcrest:hamcrest-core:1.3 и
org.apache.commons:commons-lang3:3.12.0.

Для JUnit выполнено сравнение с Apache Maven 3.10.2:
обе программы показали зависимость org.hamcrest:hamcrest-core:1.3.
Maven завершился с BUILD SUCCESS.

Таким образом, указанное выше первоначальное ограничение о том,
что сравнение с Maven ещё не выполнялось, для JUnit уже снято.
