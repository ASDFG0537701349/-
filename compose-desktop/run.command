#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v /usr/libexec/java_home >/dev/null 2>&1; then
  JAVA17_HOME="$(/usr/libexec/java_home -v 17 2>/dev/null || true)"
  if [[ -n "${JAVA17_HOME}" ]]; then
    export JAVA_HOME="${JAVA17_HOME}"
    export PATH="${JAVA_HOME}/bin:${PATH}"
  fi
fi

if ! command -v gradle >/dev/null 2>&1; then
  echo "שגיאה: Gradle לא מותקן. הרץ: brew install gradle"
  exit 1
fi

if ! command -v yt-dlp >/dev/null 2>&1; then
  echo "שגיאה: yt-dlp לא מותקן. הרץ: brew install yt-dlp"
  exit 1
fi

JAVA_MAJOR="$(java -version 2>&1 | awk -F '\"' '/version/ {print $2}' | awk -F. '{print $1}')"
if [[ "${JAVA_MAJOR}" != "17" ]]; then
  echo "שגיאה: נדרשת Java 17 להרצת Compose."
  echo "התקן: brew install --cask temurin@17"
  echo "ולאחר מכן הפעל מחדש טרמינל או הרץ: export JAVA_HOME=\$(/usr/libexec/java_home -v 17)"
  exit 1
fi

if [[ -z "${JAVA_HOME:-}" ]] && command -v /usr/libexec/java_home >/dev/null 2>&1; then
  JAVA_HOME="$(/usr/libexec/java_home -v 17 2>/dev/null || true)"
fi

if [[ -n "${JAVA_HOME:-}" ]]; then
  gradle --no-daemon -Dorg.gradle.java.home="${JAVA_HOME}" run
else
  gradle --no-daemon run
fi
