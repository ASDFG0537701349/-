# YouTube Downloader (Kotlin + Compose Material 3)

האפליקציה עברה ל־Kotlin + Compose Desktop עם UI מודרני, ופיצ'ר החיפוש הוסר לחלוטין.

## מה יש עכשיו

- עיצוב מודרני בסגנון Material 3
- הורדה של `פלייליסט` או `שיר בודד`
- בחירת פורמטי וידאו: `mp4 / mkv / webm / auto`
- בחירת פורמטי אודיו: `mp3 / m4a / wav / flac`
- הטמעת תמונת עטיפה לקבצי שירים
- שם שיר מדויק
- אפשרות שכל פלייליסט יישמר בתיקייה משלו
- האצת הורדה בחיבורים מקבילים (`aria2c`)
- אחוזי התקדמות כלליים + עצירה אמיתית
- תמיכה ב-Cookies מהדפדפן (Safari/Chrome) לפלייליסטים מוגבלים
- אם Safari נחסם בהרשאות macOS, בחר `Chrome` או `cookies.txt`
- מצב `מעקב Clipboard`: כשמזוהה קישור YouTube מתקבל פופ-אפ לפתיחה באפליקציה

## דרישות

```bash
brew install --cask temurin@17
brew install gradle yt-dlp ffmpeg aria2
```

## התקנה

```bash
cd /Users/israelfarkash/codex/youtube-playlist-downloader
./install.command
```

## הרצה

```bash
./run.command
```

## אם הייתה שגיאת קומפילציה

```bash
cd /Users/israelfarkash/codex/youtube-playlist-downloader/compose-desktop
gradle --stop
rm -rf .gradle build
./install.command
./run.command
```

## קבצי הפרויקט החדשים

- `compose-desktop/build.gradle.kts`
- `compose-desktop/src/main/kotlin/Main.kt`
- `GUIDE_HE.md` (מדריך מלא בעברית)
