# Деплой на VPS (IONOS VPS S+, Ubuntu 24.04)

Бот работает через long polling, входящие порты ему не нужны. Хватает самого маленького тарифа (VPS S+: 1 vCore / 2 ГБ RAM).
Ниже `SERVER_IP` — адрес сервера из панели IONOS, его нужно подставить вместо этих слов.
Блоки «на ноутбуке» запускаются в обычном терминале, блоки «на сервере» — уже после входа по `ssh`,
когда в приглашении видно `root@...` или `bot@...`. Если вставить блок сервера на ноутбуке, команды не найдутся.

## 1. Заказать сервер

1. На ionos.de: VPS → самый дешёвый тариф (VPS S+), дата-центр в Германии, образ **Ubuntu 24.04**.
2. В Cloud Panel → Server → SSH Keys добавить свой публичный ключ (`cat ~/.ssh/id_ed25519.pub`;
   если ключа нет: `ssh-keygen -t ed25519`). Если ключ не добавлялся при заказе, пароль root будет в панели.
3. Network → Firewall Policies: оставить открытым только TCP 22 (SSH).

## 2. Подготовить сервер (под root)

На ноутбуке:

```bash
ssh root@SERVER_IP
```

На сервере:

```bash
apt update && apt upgrade -y
apt install -y git sqlite3 unattended-upgrades
timedatectl set-timezone Europe/Berlin   # только для логов, расписание бота всегда по Киеву

# отдельный пользователь для бота, с тем же SSH-ключом
adduser --disabled-password --gecos "" bot
mkdir -p /home/bot/.ssh && cp ~/.ssh/authorized_keys /home/bot/.ssh/
chown -R bot:bot /home/bot/.ssh && chmod 700 /home/bot/.ssh && chmod 600 /home/bot/.ssh/authorized_keys

# боту можно только перезапускать свои сервисы (для deploy/update.sh)
echo 'bot ALL=(root) NOPASSWD: /usr/bin/systemctl restart fat-joke, /usr/bin/systemctl restart servo-skull' > /etc/sudoers.d/fat-joke
chmod 440 /etc/sudoers.d/fat-joke
```

Закрыть вход по паролю. Сначала проверь в другом окне терминала, что `ssh bot@SERVER_IP` пускает по ключу.
Потом на сервере под root (файл в `sshd_config.d` с `00-` в начале имени главнее настроек cloud-init):

```bash
echo 'PasswordAuthentication no' > /etc/ssh/sshd_config.d/00-no-password.conf
systemctl restart ssh
sshd -T | grep -i passwordauthentication   # должно быть: passwordauthentication no
```

## 3. Поставить бота (под bot)

На ноутбуке:

```bash
ssh bot@SERVER_IP
```

На сервере:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh && source ~/.local/bin/env
git clone https://github.com/leon740gk/FatJokeBot.git && cd FatJokeBot
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env && chmod 600 .env
nano .env   # вписать FAT_JOKE_BOT_TOKEN и FAT_JOKE_MAIN_CHAT_ID
mkdir -p telegram_bots/db_sqlite
```

## 4. Перенести базу с ноутбука

Сначала **останови бота на ноутбуке** (Ctrl+C): два бота с одним токеном мешают друг другу,
а копировать базу, в которую идёт запись, нельзя. Затем на ноутбуке, из корня проекта:

```bash
scp telegram_bots/db_sqlite/my_database.db bot@SERVER_IP:FatJokeBot/telegram_bots/db_sqlite/
```

## 5. Запустить как сервис (под root)

На ноутбуке `ssh root@SERVER_IP`, затем на сервере:

```bash
cp /home/bot/FatJokeBot/deploy/fat-joke.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now fat-joke
systemctl status fat-joke
journalctl -u fat-joke -f    # логи; выход Ctrl+C
```

Проверка: написать боту `/help` в чате. Сервис стартует сам после перезагрузки и поднимается после падения.

## Каждодневное

| Что | Команда |
|---|---|
| Обновить после `git push` (все боты) | `ssh bot@SERVER_IP FatJokeBot/deploy/update.sh` |
| Логи | `ssh bot@SERVER_IP journalctl -u fat-joke -n 100` |
| Остановить / запустить (root) | `systemctl stop fat-joke` / `systemctl start fat-joke` |
| Забрать бэкапы на ноутбук | `scp -r bot@SERVER_IP:FatJokeBot/backups ./backups-server` |

Бэкапы бот делает сам каждый день в 04:00 по Киеву (14 последних в `~/FatJokeBot/backups`).
Они лежат на том же сервере, поэтому раз в неделю-две стоит забирать их на ноутбук.

Восстановить базу: `systemctl stop fat-joke`, скопировать нужный файл из `backups/` на место
`telegram_bots/db_sqlite/my_database.db`, `systemctl start fat-joke`.

Если поменял `.env`, нужно перезапустить: `sudo systemctl restart fat-joke`.

Чтобы бот болтал через Claude, впиши в `.env` ключ с platform.claude.com: `ANTHROPIC_API_KEY=...` (один на всех ботов) и перезапусти сервисы.

## Второй бот: ServoSkull

Код у ботов общий (`telegram_bots/engine`), у каждого свои тексты (`telegram_bots/knowledge_base/<бот>/`),
настройки в том же `.env` со своим префиксом, своя база и свой systemd-сервис. Сервер и папка `~/FatJokeBot` те же.

1. Токен нового бота от @BotFather вписать в `.env` на сервере (под bot, `nano ~/FatJokeBot/.env`):
   `SERVO_SKULL_BOT_TOKEN=...` и `SERVO_SKULL_MAIN_CHAT_ID=...` (ID чата покажет `/chat_id` в группе).
2. Под root разрешить боту перезапускать и новый сервис, поставить его и запустить:

```bash
echo 'bot ALL=(root) NOPASSWD: /usr/bin/systemctl restart fat-joke, /usr/bin/systemctl restart servo-skull' > /etc/sudoers.d/fat-joke
chmod 440 /etc/sudoers.d/fat-joke
cp /home/bot/FatJokeBot/deploy/servo-skull.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now servo-skull
journalctl -u servo-skull -f
```

Дальше `deploy/update.sh` обновляет и перезапускает оба бота. База ServoSkull — `telegram_bots/db_sqlite/servo_skull.db`,
бэкапы — `backups/servo_skull/`. Логи: `journalctl -u servo-skull -n 100`.
