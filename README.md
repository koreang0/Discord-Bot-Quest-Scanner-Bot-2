# Discord Quest Scanner

مشروع Python جاهز للرفع إلى GitHub والنشر كـ Render Background Worker.

## الملفات

- bot.py
- config.py
- database.py
- quest_source.py
- requirements.txt
- render.yaml
- .env.example
- .gitignore

## Render

سيستخدم Render تلقائيا:

Build:
`pip install -r requirements.txt`

Start:
`python bot.py`

Environment Variables:

`DISCORD_TOKEN`
`DISCORD_GUILD_ID`
`QUEST_CHANNEL_ID`
`SCAN_INTERVAL_SECONDS`
`QUEST_SOURCE_URL`

## مهم

Discord لا يوفر في الـDeveloper API العام endpoint موثقًا يعرض جميع Discord Quests لكل المستخدمين. لذلك `QUEST_SOURCE_URL` هو Adapter لمصدر Quest-data خارجي مشروع ومسموح لك باستخدامه.

لا تضع Discord user token ولا تستخدم self-bot.

## GitHub

ارفع الملفات الموجودة في جذر المشروع. لا ترفع `.env`.

## قاعدة البيانات

المثال يستخدم SQLite. في نشر Production عام يفضل PostgreSQL لأن ملفات Background Worker ليست قاعدة بيانات دائمة مناسبة عند إعادة إنشاء الخدمة.

## الأوامر

`/quests`
`/quests country:KR`
`/quests game:MapleStory`
`/scan`
`/status`
