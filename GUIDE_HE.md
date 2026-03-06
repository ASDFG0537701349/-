# מדריך מלא - YouTube Downloader Desktop

## מה האפליקציה עושה

האפליקציה מורידה וידאו/אודיו מיוטיוב באמצעות `yt-dlp`, עם ממשק גרפי ל-macOS.

## סוגי קישורים ומה יעבוד

1. פלייליסט רגיל (`list=PL...`) - נתמך.
2. פלייליסט אלבום/אוסף (`list=OLAK...`) - לרוב נתמך.
3. Mix/Radio אוטומטי (`list=RD...` / `RDMM...`) - לרוב **לא נתמך**.

## למה RD/RDMM לא עובד

קישורי RD הם פלייליסטים דינמיים של YouTube Music (רדיו/מיקס) ש-YouTube מסמן לעיתים כ-`unviewable`.
זה לא בהכרח בעיה בהרשאות שלך או בתוכנה, אלא סוג מקור שלא תמיד ניתן להורדה דרך `yt-dlp`.

## מה עושים כשפלייליסט לא עובד

1. פותחים את המיקס ביוטיוב/YouTube Music.
2. לוחצים `Save to playlist`.
3. יוצרים פלייליסט רגיל משלך.
4. מדביקים באפליקציה את הקישור החדש של הפלייליסט הרגיל.

## חיבור חשבון - מה זה נותן

- מאפשר גישה לתוכן שדורש משתמש מחובר.
- יכול לעזור בחלק מההגבלות.
- לא מבטיח הורדה של RD/RDMM.

## Cookies מהדפדפן

באפליקציה ניתן לבחור מקור Cookies:
- Chrome
- Safari
- קובץ `cookies.txt`

אם Safari מחזיר `Operation not permitted`, יש לעבור ל-Chrome או `cookies.txt`.

## טיפים ליציבות

1. השאר `Embed metadata` פעיל.
2. ודא `ffmpeg` מותקן.
3. אם יש בעיית גישה - נסה `Chrome cookies` לפני `Safari`.

## קבצים ותוצרי build

- קובץ DMG:
`compose-desktop/build/compose/binaries/main/dmg/YouTubeDownloader-1.0.0.dmg`

