# What the bot says outside of the jokes: buttons, answers to commands, summaries.
# {names} in braces are filled in by the engine (telegram_bots/engine); word forms are (1, 2-4, 5+) for plural().

# /me and /ranks
rank_up = "⬆️ {who} поднимается до ранга {rank}!"
profile_rank = "🏅 Ранг: {rank}, {points} BP"
profile_next_rank = "   до {rank}: ещё {points} BP"
profile_answers = "✅ Верных ответов: {correct}, лучшая серия: {streak}"
profile_loot = "⚔️ Объектов из «Бам»: {count}"
profile_top_loot = ", из них Лордов: {count}"
profile_fat_days = "🍩 Жиртрест дня: {count} {times}"
profile_parties = "🎮 Пати: {count}"
profile_duels = "🤺 Побед в дуэлях: {count}"
profile_achievements = "Достижения {have}/{total}:"
profile_locked = "\nЕщё закрыты:"
ranks_empty = "Рейтинг пока пуст. Ловите объекты в «Бам» ⚔️"
ranks_title = "🏆 Рейтинг чата по BP:\n"
ranks_footer = "\nСвой профиль: /me"

# duel bets, /bet
bet_too_late = 'Ставки принимаются, только пока вызов не принят ⏳'
bet_by_duelist = 'Дуэлянтам ставить нельзя, это договорняк 😏'
bet_on_outsider = 'Этот человек не участвует в дуэли'
bet_too_small = 'Ставка должна быть хотя бы 1 BP'
bet_other_side = 'Ты уже поставил(а) на другого, переобуваться нельзя 👟'
bet_too_big = 'Не больше {max} BP на одну дуэль'
bet_no_money = 'Не хватает BP: у тебя {balance} BP'
bank_empty = '💰 Ставок пока нет. Кнопки ниже или /bet <сумма> @ник, до {max} BP'
bank_side = 'на {name} {amount}'
bank = '💰 Банк: {total} BP ({parts})'
bets_settled = '💰 Ставки:'

# duels, /duel
duel_topic = ' по теме {topic}'
duel_challenge = '⚔️ {challenger} вызывает {opponent} на дуэль{topic}!\n\nОдин вопрос на двоих. Кто ответит правильно и быстрее, забирает {prize} BP.\nУ {opponent} есть {minutes} минут, чтобы принять вызов.'
duel_title = '⚔️ Дуэль: {challenger} vs {opponent}'
duel_question = '⚔️ Дуэль: {challenger} vs {opponent}\n⏱ {seconds} секунд, отвечают только дуэлянты\n\n'
duel_no_answer = '😴 {name} не успел(а) ответить'
duel_answer = '{mark} {name}: {option} ({seconds} с)'
duel_winner = '🏆 Побеждает {winner}! +{prize} BP'
duel_draw = '🤝 Ничья, BP остаются при своих.'
duel_expired = "⌛ {opponent} так и не принял(а) вызов {challenger}. Струсил(а)?"

# IQ from the quiz, /show_iq; lowest IQ -> [title, emoji]
iq_levels = {
    0: ["Пускает слюни...", "🤤"],
    71: ["Обезьяна с гранатой", "🙊"],
    85: ["Homo Sapiens обыкновенный", "🙂"],
    116: ["Человек, которому черепушка жмёт :)", "🤓"],
    145: ["Мега мозг!", "🤯"],
    160: ["Кодзима нервно курит...", "🤩"],
    500: ["Boss of the GYM!!!", "😈"],
}
iq_row = "{prize}{name} имеет уровень интеллекта: {iq}. \n{title} -> {emoji}\n=============================\n"
iq_up = "Твой уровень IQ вырос с {old} до {new}!\n{name} умнеет!\nАй молодчинка :)"
iq_down = "Твой уровень IQ упал с {old} до {new}!\nОй-ой, {name} понемногу тупеет :(\nБудешь ням-ням димедрольчик?"
anti_cheat = (
    "Читер в чате!!!\n"
    "{name} хочет всех надурить и пытается ответить на вопрос, на который уже знает верный ответ!\n"
    "Вот как тебе не стыдно, GENIUS?"
)

# "Жиртрест дня", /fatstats
times_forms = ("раз", "раза", "раз")
fat_stats_empty = "Жиртрестов ещё не было. Исправим: /fat 🍩"
fat_stats_title = "🍔 Зал славы жиртрестов:\n"

# the loot under "Бам"
loot_first_takes = "Кто первый нажмёт, тот и заберёт: +{points} BP"

# /members
members_present = '👥 В чате ({count}):'
members_gone = '\n🚪 Ушли ({count}):'
members_footer = '\nКто ни разу не писал при боте, появится здесь после первого сообщения.'
members_left_on = ", ушёл(ла) {date}"
members_gone_days = "🚪 Ушли за {days} {day_word} ({count}):"
members_none_gone = "За {days} {day_word} никто не ушёл 👌"
members_how_to = "/members — кто в чате и кто ушёл, /members 3 — кто ушёл за последние 3 дня (до {max})"

# /party
party_title = '🎮 Собираем пати в MLBB!'
party_count = '\nВ деле {count}/{size}:'
party_gathered = '\n✅ Пати собрана!'
party_expired = '\n💨 Не собрались за {minutes} минут. Новая пати: /party'
party_join_hint = '\nЖми «Я в деле» 👇'
party_call = ' — пати собрана, заходим в игру! 🎮'

# the quiz
question_forms = ("вопрос", "вопроса", "вопросов")
quiz_limit = "На сегодня всё: {limit} {questions} в день 🧠🔥\nМозгу нужен отдых, новые вопросы — завтра с 00:00 по Киеву."
quiz_pick_topic = "Какую тему хотите? 👇"
quiz_right_answer = "Правильный ответ: {answer}"
quiz_expired = "⏰ Время вышло, никто не ответил!"
answered_none = "Вот ленивая срака! Ещё ни на один вопрос не ответили ("
answered_anonymous = 'Анонимно не вижу, чьи это ответы 🙈 Напиши от себя'
anonymous_sender = 'Анонимно не вижу, кто ты 🙈 Напиши от себя'
answered_title = "Вы уже ответили на следующие вопросы:\n"
leaders_title = "Лидеры в дисциплине {topic}, сезон {season}\nvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv\n"
leaders_row = "{name}: {count} верных ответов\n==============================\n"
all_leaders_title = "🏆 Лидеры викторины по темам, текущие сезоны"
all_leaders_topic = "\n{topic}, сезон {season}:"
all_leaders_empty = "\nПока без лидеров: {topics}"
all_leaders_footer = "\nСыграть: /quiz"
season_end = "🏁 Сезон {season} в дисциплине {topic} завершён! Вопросы закончились.\n"
season_winners = "Победители:\n"
season_no_winners = "Победителей нет, никто не ответил правильно (\n"
season_next = "\nНачинаем сезон {season}!"
disciplines_title = "Дисциплины викторины:\n"
disciplines_row = "{marker}{code}: {title} ({count} {questions})\n"
disciplines_footer = (
    "\nВопрос на любую тему: /quiz <тема>, например /quiz мобла"
    "\nСменить тему вопросов по расписанию (только админы чата): /discipline <тема>"
)

# "we miss you" roll call of the inactive
day_forms = ("день", "дня", "дней")
miss_you_title = "Внимание! Внимание!\nНаш бот разыскивает пропавших без вести!\n"
miss_you_row = "{name} @{username}, о тебе мы не слышали уже {days} {days_word} :(\n"
miss_you_footer = "Бот и весь чат скучают по вам...\nНапишите, как у вас дела.\nЖдём вас :)"

# the weekly summary, /week
message_forms = ("сообщение", "сообщения", "сообщений")
right_answer_forms = ("верный ответ", "верных ответа", "верных ответов")
week_title = "📅 Итоги недели {first} – {last}"
week_talkers = "💬 Болтуны недели:"
week_total = "Всего в чате: {count} {messages}"
week_brains = "🧠 Мозги недели:"
week_farmers = "⚔️ Фармеры недели:"
week_top_loot = ", Лордов: {count}"
week_fatties = "🍩 Жиртресты недели: {names}"
week_medals = "🏆 Новые медали:"
week_parties = "🎮 Собрано пати: {count}"
week_quote = "📜 Цитата недели"
week_silent = "🦗 Молчуны недели: {names}. Мы скучаем, напишите хоть что-нибудь!"
week_mvp = "👑 MVP недели: {name}!"
week_quiet = "Тихая неделя... Даже жиртреста никто не вычислил. Исправляйтесь: /fat /quiz /party 🙃"

# the monthly standings: the top 3 on the 1st for the giveaway, /month for the month so far
month_names = (
    "январь", "февраль", "март", "апрель", "май", "июнь",
    "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь",
)
month_summary_title = "🏆 Итоги месяца: {month}\nТоп-3 по BP, заработанным в этом месяце:"
month_summary_empty = "В этом месяце никто не заработал BP 🦗"
month_summary_footer = "Поздравляем победителей! 🎉\nНовый месяц уже начался, все снова с нуля: баффы, игры и дуэли ждут. Свой счёт: /month"
month_current_title = "📈 Рейтинг месяца: {month}\nBP, заработанные с 1-го числа:"
month_current_empty = "В этом месяце ещё никто не заработал BP. Пора это исправить ⚔️"
month_current_footer = (
    "Топ-3 объявляем 1-го числа в 12:00. Ставки не считаются, админы не участвуют.\nОбщий рейтинг: /ranks"
)

# "Кто из нас…" poll results
vote_forms = ("голос", "голоса", "голосов")
who_no_votes = "🗳 «{question}»\n\nНикто не проголосовал 😴 Видимо, все сразу поняли, о ком речь."
who_result = "🗳 «{question}»\n\nПо мнению чата, это "
who_and = " и "
who_shared = ", делят титул поровну 🤝"

# quiz and other commands
chat_id = 'ID этого чата: {id}'
unknown_topic = 'Не знаю такой темы 🤔\n\n'
own_question_first = 'Сначала ответь на свой вопрос 👆'
discipline_admins_only = 'Менять дисциплину могут только админы чата 😈'
discipline_set = 'Теперь вопросы по расписанию на тему {topic}! Следующий вопрос: /quiz'

# duel and bet commands and buttons
duel_how_to = 'Кого вызываешь? Ответь /duel на сообщение соперника или напиши /duel @ник (можно с темой: /duel @ник мобла)'
duel_unknown_person = 'Не знаю такого человека в чате 🤔'
duel_self = 'Дуэль с самим собой? Это называется шизофрения 🙃'
duel_no_pictures = 'Мемы в дуэлях не разыгрываются, выбери другую тему или вызывай без темы 🖼'
duel_busy_you = 'У тебя уже есть незаконченная дуэль ⚔️'
duel_busy_opponent = 'У соперника уже есть незаконченная дуэль ⚔️'
duel_accept_button = '⚔️ Принять'
duel_decline_button = '🏳️ Отказаться'
bet_button = '💰 +{stake} на {name}'
duel_over = 'Эта дуэль уже закончилась'
bet_taken = 'Ставка принята! Всего {total} BP 💰'
bet_how_to = 'Ставки на дуэли: /bet <сумма> @ник, например /bet 20 @alex, до {max} BP.\nСтавить можно, пока вызов не принят. Или жми кнопки под вызовом 💰'
bet_no_duel = 'У {name} сейчас нет дуэли, на которую можно поставить 🤷'
bet_placed = '💰 {who} ставит {amount} BP на {name}!'
duel_stale = 'Вызов уже не актуален'
duel_cancelled = '🏳️ {name} отменил(а) вызов.'
duel_declined = '🏳️ {name} отказался(ась) от дуэли.'
bets_refunded = '\n💰 Ставки вернули.'
duel_not_you = 'Это не тебя вызвали 🍿'
duel_go = 'Поехали! ⚔️'
duel_watch_only = 'Ты не участвуешь в этой дуэли, просто смотри 🍿'
duel_already_answered = 'Ты уже ответил(а), ждём соперника ⏳'
duel_answer_taken = 'Ответ принят, ждём соперника ⏳'

# admin commands
group_only = 'Эта команда работает только в группе 👥'
members_admins_only = 'Проверять участников могут только админы чата 😈'

# party buttons
party_dead = 'Эта пати уже не работает, собери новую: /party'
party_join_button = '✅ Я в деле'
party_leave_button = '❌ Выхожу'
party_already_open = 'Пати уже собирается, жми кнопку тут 👆'
party_already_gathered = 'Пати уже собрана 🎮'
party_already_in = 'Ты уже в пати 😉'
party_joined = 'Ты в деле! 🎮'
party_not_in = 'Тебя и так нет в пати 🤷'
party_left = 'Ты вышел из пати'

# quiz buttons
topic_button_dead = 'Эта кнопка уже не работает, напишите /quiz'
topic_not_yours = 'Это не твой /quiz 😉 Вызови свой: /quiz'
topic_taken = 'Тему уже выбрали'
own_question_above = 'Сначала ответь на свой вопрос, он выше 👆'
question_closed = 'Этот вопрос уже закрыт'
question_not_yours = 'Ворюга! 😈 Это вопрос для {name}. Вызови свой: /quiz'

# quote book, /save and /quote
quote_book_empty = 'Цитатник пока пуст 📭\nОтветь командой /save на смешное сообщение, и оно попадёт сюда.'
save_how_to = 'Ответь командой /save на сообщение, которое надо увековечить 📜'
save_text_only = 'В цитатник попадает только текст 🤷'
unknown_author = 'Неизвестный гений'
quote_already_saved = 'Эта цитата уже в цитатнике 📜'
quote_saved = 'Сохранено в цитатник 📜 Всего цитат: {count}'
quote_none_of = 'У «{author}» цитат пока нет 🤔'
quote_of_the_day = '📜 Цитата дня'
unquote_admins_only = 'Удалять цитаты могут только админы чата 😈'
unquote_how_to = 'Ответь командой /unquote на цитату (или на сообщение, которое сохранили через /save), и её не станет 🗑'
unquote_not_found = 'Этого сообщения нет в цитатнике 🤔'
unquote_done = 'Цитата удалена из цитатника 🗑 Осталось цитат: {count}'

# /who
who_already_open = 'Опрос уже идёт, голосуй тут 👆'
who_not_enough = 'Для опроса нужно хотя бы двое знакомых боту людей в чате 🤷'

# birthdays, /birthday and /birthdays
year_forms = ("год", "года", "лет")
birthday_how_to = (
    "Указать свой день рождения: /birthday 03.05 или с годом /birthday 03.05.1990\n"
    "Админ может указать за другого: ответить /birthday 03.05 на его сообщение. Забыть дату: /birthday -"
)
birthday_known = "🎂 День рождения {name}: {date}"
birthday_unknown = "🎂 Дня рождения пока не знаю."
birthday_saved = "🎂 Запомнил: {name} празднует {date}. Утром в этот день поздравим!"
birthday_forgotten = "🗑 Забыл день рождения {name}."
birthday_bad_date = "Не похоже на дату 🤔"
birthday_admins_only = "Указывать день рождения за других могут только админы чата 😈"
birthdays_empty = "Ни одного дня рождения пока не знаю 🤷\nУкажи свой: /birthday 03.05"
birthdays_title = "🎉 Ближайшие дни рождения:\n"
birthdays_today = "сегодня!"
birthdays_in = "через {days} {days_word}"
birthdays_footer = "\nДобавить свой: /birthday 03.05"
birthday_age = " — {age} {years}!"
birthday_openers = [
    "🎉 Внимание, чат! Сегодня день рождения!",
    "🥳 Бам! Сегодня у нас именинник!",
    "🎈 Отложите булочки, сегодня праздник!",
]
birthday_wishes = [
    "Поздравляем! Здоровья, денег, побед в каждой катке и чтобы жиртрестом дня тебя выбирали только по любви 🍩",
    "С днём рождения! Пусть IQ растёт, а вес — наоборот 🎂",
    "Поздравляем! Пусть баги обходят стороной, а торт будет большим 🎁",
    "С днём рождения! Желаем мифического ранга в жизни и легендарного дропа каждый день 🏆",
]

# gaming news, /news
news_title = "📰 Новости, {date}"
news_empty = "Свежих новостей пока нет, всё уже было 📰"
news_off = "Новости у этого бота выключены 📰"

# chat games: /vs, /tonight, /guess and the question of the day, see chat_games_data.py
chat_games_off = "Такого у этого бота пока нет 🤷"
riddle_start = "🎮 Угадай игру!\n\n{riddle}\n\nПиши ответ в чат, первый угадавший получит {points} {xp}"
riddle_hint = "💡 Подсказка {number}: {hint}\nТеперь за ответ {points} {xp}"
riddle_solved = "🎉 {who} угадал(а)! Это {answer}. +{points} {xp}"
riddle_revealed = "⌛ Никто не угадал. Ответ: {answer}"
riddle_already_open = "Загадка уже висит, отгадывай 👆"
daily_question = "❓ Вопрос дня: {question}\n\nОтвечай реплаем на это сообщение, за ответ +{points} {xp}"

# anonymous messages, /anon
anon_how_to = "🕵️ Напиши мне в личку /anon и текст, и я отправлю его в чат без имени. Не больше {limit} в день."
anon_in_private = "🤫 Анонимки пишут мне в личку: {link}"
anon_post = "🕵️ Анонимно:\n\n{text}"
anon_sent = "Отправлено 🤫 В чате никто не узнает, что это ты."
anon_not_member = "Анонимки могут писать только участники чата 🤷"
anon_limit = "На сегодня хватит: не больше {limit} анонимок в день 🤐"
anon_too_long = "Слишком длинно, максимум {limit} символов ✂️"
anon_off = "Анонимки у этого бота выключены 🤐"

# talking to Claude: /ask, a mention or a reply, see ai_data.py
ai_off = "Поболтать со мной можно только в нашем чате, да и то когда мозг подключён 🧠"
ai_how_to = "Спрашивай: /ask почему небо синее. А ещё можно позвать меня через @ или ответить на моё сообщение."
ai_limit = "На сегодня ты меня заговорил(а): {limit} ответов в день, приходи завтра 🥱"
ai_chat_limit = "Всё, чат, на сегодня я выговорился. Продолжим завтра 🥱"
ai_refused = "Не, на такое я отвечать не буду. Давай о чём-нибудь другом 🙈"
ai_failed = "Мозг завис, перезагружаю. Попробуй чуть позже 🫠"

# the BP shop, /shop; {price} in the items is filled in by the engine
profile_title = "🏷 Титул: {title}"
shop_title = "🛒 Магазин. У тебя {balance} BP\n"
shop_items = {
    "roast": "🔥 /roast @ник — заказать прожарку у бота, {price} BP. Ответом на сообщение тоже работает",
    "title": "🏷 /title текст — титул в профиле /me, {price} BP",
    "shield": "🛡 /shield — иммунитет от жиртреста дня на сегодня, {price} BP",
    "bribe": "💸 /bribe — купить себе +1 голос в идущем опросе «Кто из нас…», {price} BP",
}
shop_footer = "\nПотраченные BP уходят из рейтинга, так что думай, прежде чем шиковать 💅"
shop_no_money = "Это стоит {price} BP, а у тебя {balance}. Иди фарми 🌾"
title_how_to = "Титул в профиле /me за {price} BP: /title Повелитель Черепах. До {length} символов"
title_bad = "Такой титул не повесить: нужен текст до {length} символов"
title_bought = "🏷 {who} теперь «{title}». Купил(а) за свои, имеет право"
shield_too_late = "Жиртрест дня уже выбран, щит поздно покупать 🍩"
shield_already = "Щит на сегодня у тебя уже есть 🛡"
shield_bought = "🛡 {who} купил(а) иммунитет от жиртреста на сегодня. Жиром откупился(ась) 💰"
fat_all_shielded = "Все откупились щитами, жиртреста сегодня не будет. Капитализм победил 💸"
bribe_no_poll = "Сейчас нет опроса «Кто из нас…», подкупать некого 🗳"
bribe_not_option = "Тебя нет в вариантах этого опроса, голос себе не купить 🤷"
bribe_already = "Ты уже купил(а) голос в этом опросе, совесть имей 😏"
bribe_bought = "💸 {who} купил(а) себе +1 голос в этом опросе. Демократия, которую мы заслужили"
who_bribed = "\n💸 С купленными голосами: {names}"
roast_how_to = "Кого жарим? /roast @ник или ответь /roast на сообщение. Стоит {price} BP 🔥"
roast_nothing = "Я ещё не набрал на {name} компромата, пусть сначала что-нибудь напишет в чат 🕵️"

# bets on anything, /predict
predict_how_to = "Пари на что угодно: /predict Lars опять опоздает на катку.\nОстальные ставят по {stake} BP кнопками «сбудется» или «нет», до {max} BP на человека, исход отмечаешь ты."
predict_too_long = "Слишком длинно, максимум {length} символов ✂️"
predict_open = "🔮 Пари от {author}:\n«{text}»\n\n{bank}\n\nСтавки принимаются {hours} ч. Исход отмечает {author}, а если за {days} дней не отметит, ставки вернутся."
predict_bank_empty = "💰 Ставок пока нет, до {max} BP на человека"
predict_bank = "💰 Сбудется: {yes} BP, не сбудется: {no} BP (ставок: {count})"
predict_yes_button = "✅ +{stake} сбудется"
predict_no_button = "❌ +{stake} не сбудется"
predict_came_true_button = "Сбылось"
predict_failed_button = "Не сбылось"
predict_cancel_button = "Отменить"
predict_over = "Это пари уже закончилось"
predict_bets_closed = "Ставки на это пари уже не принимаются ⏳"
predict_by_author = "Ставить на своё же пари нельзя, это договорняк 😏"
predict_too_big = "Не больше {max} BP на одно пари"
predict_not_author = "Исход отмечает автор пари 🤚"
predict_result = {
    "yes": "🔮 «{text}»\n\n✅ Сбылось! Так сказал(а) {author}.",
    "no": "🔮 «{text}»\n\n❌ Не сбылось. Так сказал(а) {author}.",
    "cancelled": "🔮 «{text}»\n\n🚫 Пари отменено, ставки вернулись.",
    "expired": "🔮 «{text}»\n\n⌛ {author} так и не сказал(а), чем всё кончилось. Ставки вернулись.",
}
