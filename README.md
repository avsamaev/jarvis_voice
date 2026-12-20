# Jarvis Voice

Русскоязычный голосовой помощник для Samsung, Home Assistant в Docker и Xiaomi Mi TV. [Команды и ограничения](Команды%20Джарвиса.md).

## Чему ещё научить Джарвиса?

[Предложите функцию](https://github.com/avsamaev/jarvis_voice/issues/new?template=feature.yml) — напишите, какую фразу вы хотели бы сказать и что должно произойти. Будем читать предложения и добавлять новые возможности.

Если похожая идея уже есть в [списке предложений](https://github.com/avsamaev/jarvis_voice/issues), поставьте 👍 или добавьте свой пример в комментариях. Так нам будет проще выбрать, с чего начать.

## Новые голосовые команды

[20 примеров для дома](Команды%20Джарвиса.md#20-новых-возможностей) включают таймеры с именами, отметки покупок, мировое время, расчёты и подробный прогноз. Изменения касаются компонента `jarvis_code`. Для работающей установки обновите этот компонент целиком с сохранением локальных настроек и перезапустите Home Assistant в удобное время. Обновлять APK не требуется.

## Как это работает

Слово «Джарвис» распознаётся на телефоне. После сигнала телефон отправляет до 15 секунд звука в локальный обработчик. Whisper распознаёт речь. Home Assistant выполняет команды, хранит таймеры и выбирает устройство для ответа. При выключенном ТВ отвечает Samsung. Яндекс Станция не требуется.

## Что сохранено

- `wake/` — приложение Android arm64 для телефона. Фоновый микрофон, распознавание, будильники и синтез речи.
- `tv-voice/` — приложение для ТВ. Локальная речь, временное уменьшение громкости и восстановление звука.
- `jarvis_code/` — интеграция Home Assistant. `jarvis_assist/` — дополнительный агент Assist.
- `station-intents.yaml` — исходные команды телевизора, которые читает интеграция. Название унаследовано от прежней настройки. Подключать Станцию не нужно.
- `catalog/` — поиск ВК Видео через Playwright. В опубликованной сборке используется базовый образ с Chromium вместо локального образа Chrome.
- `kp-search.sh` — старый сценарий экранного поиска одного фильма, для обычного серверного поиска не нужен.

Репозиторий содержит исходники и переносимый шаблон развёртывания. Рабочие ключи, настройки учётных записей, база Home Assistant, аудио и файлы подписей не включены. Не запускайте второй экземпляр Compose поверх действующей установки. Для отдельного стенда проверьте порт и свободную подсеть.

## Первое развёртывание

1. Установите Docker Compose, Python 3.10+ и PyYAML. Скопируйте `.env.example` в `.env` и задайте HA_BIND равным адресу локального интерфейса сервера. По умолчанию порт доступен только на сервере. Проверьте разрешённые подсети в `jarvis_code/voice.py`. Не публикуйте интерфейс в интернете. Сообщения телефона защищены AES-GCM, общий интерфейс Home Assistant использует HTTP в локальной сети.
2. Запустите `docker compose up -d --build`. Дождитесь загрузки модели Whisper small. Настройте Home Assistant, Android TV Remote и Android Debug Bridge для ТВ. Сверьте имена сущностей `media_player.android_tv`, `remote.mitv_mssp1` и `media_player.mitv_mssp1` в YAML и Python с вашей установкой. Команды панели рассчитаны на MiTV-MSSP1 с параметром power_picture_off. Для другой модели проверьте управление экраном отдельно.
3. Скопируйте компоненты в контейнер и включите строку `jarvis_code:` в /config/configuration.yaml. Файлы /config/.jarvis-zai и /config/.jarvis-voice должны быть доступны только владельцу. Первый содержит ключ Z.AI, второй — 32 случайных байта в Base64 без переводов строк. Пример ниже рассчитан на новую установку. Секреты не помещайте в Git.
4. После установки APK на телефон передайте ему тот же секрет сопряжения по авторизованному ADB. Перезапустите Home Assistant. На телефоне разрешите уведомления и микрофон, назначьте «Джарвис дома» цифровым помощником и запустите службу. Проверьте локальный русский голос на обоих устройствах.
5. Для проверки вызовите в Home Assistant действие `jarvis_code.ask` с полем `text`, например «Джарвис, который час?». Для голосового ввода скажите «Джарвис», после сигнала задайте вопрос.

Пример команд из корня проекта в Bash для новой установки. Задайте PHONE и TV равными идентификаторам из adb devices.

```bash
docker compose exec -T homeassistant mkdir -p /config/custom_components
docker compose cp jarvis_code homeassistant:/config/custom_components/
docker compose cp jarvis_assist homeassistant:/config/custom_components/
docker compose cp station-intents.yaml homeassistant:/config/
read -rs -p 'Z.AI API key ' KEY
printf '%s' "$KEY" | docker compose exec -T homeassistant sh -c 'umask 077; set -C; cat > /config/.jarvis-zai'
unset KEY
docker compose exec -T homeassistant sh -c 'umask 077; set -C; python -c "import base64,secrets;print(base64.b64encode(secrets.token_bytes(32)).decode(),end=chr(10))" | tr -d "\n" > /config/.jarvis-voice'
docker compose exec -T homeassistant cat /config/.jarvis-voice | adb -s "$PHONE" shell content write --uri content://local.jarvis.samsung.pair/setup
docker compose restart homeassistant
```

## Город для погоды

При первом открытии «Джарвис дома» спросит, для какого города нужен прогноз. Введите название, нажмите «Найти» и выберите нужный регион из списка. Если выбрали «Позже», вернитесь к настройке через кнопку «Город для погоды». Там же можно изменить город или сбросить выбор. Пока город не выбран, Джарвис подскажет, как его указать.

Телефон отправляет запрос на домашний сервер. Для поиска сервер передаёт название в [Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api), для прогноза — координаты города и его часовой пояс. Данные населённых пунктов предоставлены [GeoNames](https://www.geonames.org/). Выбор хранится в Home Assistant и действует на весь дом. Он не меняет время уже настроенных будильников.

## Сборка Android

Нужны JDK, Android SDK Build Tools с d8, aapt, aapt2, apksigner и zipalign в PATH, а также curl, zip и OpenSSL. Скрипт зависимостей берёт библиотеку из [Home Assistant Android](https://github.com/home-assistant/android/releases/tag/2026.11.1) и модель Jarvis из [Tater Wake Words](https://github.com/TaterTotterson/Tater-Wake-Words), проверяя SHA-256. Условия использования соответствующих проектов действуют отдельно.

```bash
export ANDROID_JAR="$ANDROID_HOME/platforms/android-35/android.jar"
export TV_ANDROID_JAR="$ANDROID_HOME/platforms/android-28/android.jar"
export HA_IP="192.168.1.10"  # пример, замените адресом сервера
python3 wake/assets.py
bash wake/build.sh
bash tv-voice/build.sh
adb -s "$PHONE" install -r build/wake/wake.apk
adb -s "$TV" install -r build/tv/jarvis/voice.apk
```

Первый запуск генерирует новые ключи в build/. Для обновления уже установленных приложений нужны оригинальные ключи подписи и пароли. Храните их отдельно. Сборка с другой подписью не обновит действующее приложение.

## Данные и тесты

Расписание и команды управления работают локально. Для общих вопросов и подбора названий фильмов используется Z.AI. Поиск передаёт названия фильмов внешним каталогам. Для прогноза [Open-Meteo](https://open-meteo.com/) используются координаты и часовой пояс выбранного населённого пункта. Доступ к GPS не требуется. Whisper может писать распознанный текст в локальный журнал. Удалённая публикация журналов не требуется.

```bash
python3 -m pip install PyYAML
python3 test-clock.py
python3 test-tv-routes.py
python3 test-movie-commands.py
python3 test-weather.py
python3 test-features.py
```

Тесты проверяют обработку текста и контрольные ответы без физических команд устройствам. Проверяйте доступность каталогов и проигрывателей после обновлений приложений.

### Ночные часы для MiTV-MSSP1

Для сборки нужны JDK, OpenSSL, Android SDK Build Tools в PATH и путь к android.jar API 28 в TV_ANDROID_JAR. Из корня проекта выполните

```sh
bash night-clock/build.sh
adb -s "$TV_SERIAL" install -r build/nightclock/clock.apk
```

Укажите адрес подключённого ТВ в TV_SERIAL. Сохраните локально ключ подписи и файл pass из build/nightclock для обновлений. Перенесите весь jarvis_code вместе с night.sh и обновите station-intents.yaml в Home Assistant, затем перезапустите Home Assistant.

«Джарвис, покажи ночные часы» ставит активное видео на паузу, открывает часы и выставляет подсветку и громкость динамиков на 1 из 100. Значок отключённого звука исчезает. **Звук остаётся включённым** и может быть слышен. Экран остаётся включённым, цифры периодически смещаются.

Перед переходом к просмотру скажите «Джарвис, убери часы». Команда возвращает исходную подсветку и состояние экрана без автоматического запуска видео. Если экран был погашен Джарвисом, прежняя громкость вернётся по команде «Включи телевизор». Выход через пульт сам по себе настройки не восстанавливает.
