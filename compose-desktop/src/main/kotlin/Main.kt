import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Window
import androidx.compose.ui.window.application
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.awt.Desktop
import java.awt.EventQueue
import java.awt.FileDialog
import java.awt.Frame
import java.awt.Toolkit
import java.awt.datatransfer.DataFlavor
import java.io.File
import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.Paths

private val PREFS_PATH: Path = Paths.get(System.getProperty("user.home"), ".yt_downloader_compose_prefs.json")

@Serializable
data class AppPrefs(
    val outputDir: String = Paths.get(System.getProperty("user.home"), "Downloads").toString(),
    val sourceType: String = "playlist",
    val mode: String = "video",
    val videoQuality: String = "1080p",
    val videoContainer: String = "mp4",
    val audioQuality: String = "320",
    val audioFormat: String = "mp3",
    val separatePlaylistFolder: Boolean = true,
    val exactTitle: Boolean = true,
    val embedCover: Boolean = true,
    val embedMetadata: Boolean = true,
    val archive: Boolean = true,
    val useAccelerator: Boolean = true,
    val parallelParts: String = "8",
    val speedLimitMbps: String = "0",
    val useBrowserCookies: Boolean = false,
    val cookiesBrowser: String = "chrome",
    val cookiesFilePath: String = "",
    val watchClipboard: Boolean = true
)

private enum class DownloadResult {
    SUCCESS,
    FAILED,
    CANCELLED
}

fun main() = application {
    Window(onCloseRequest = ::exitApplication, title = "YouTube Downloader - Material 3") {
        MaterialTheme {
            App()
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun App() {
    val scope = rememberCoroutineScope()
    val snackbars = remember { SnackbarHostState() }

    var prefs by remember { mutableStateOf(loadPrefs()) }

    var url by remember { mutableStateOf("") }
    var outputDir by remember { mutableStateOf(prefs.outputDir) }
    var sourceType by remember { mutableStateOf(prefs.sourceType) }
    var mode by remember { mutableStateOf(prefs.mode) }
    var videoQuality by remember { mutableStateOf(prefs.videoQuality) }
    var videoContainer by remember { mutableStateOf(prefs.videoContainer) }
    var audioQuality by remember { mutableStateOf(prefs.audioQuality) }
    var audioFormat by remember { mutableStateOf(prefs.audioFormat) }
    var separatePlaylistFolder by remember { mutableStateOf(prefs.separatePlaylistFolder) }
    var exactTitle by remember { mutableStateOf(prefs.exactTitle) }
    var embedCover by remember { mutableStateOf(prefs.embedCover) }
    var embedMetadata by remember { mutableStateOf(prefs.embedMetadata) }
    var archive by remember { mutableStateOf(prefs.archive) }
    var useAccelerator by remember { mutableStateOf(prefs.useAccelerator) }
    var parallelParts by remember { mutableStateOf(prefs.parallelParts) }
    var speedLimit by remember { mutableStateOf(prefs.speedLimitMbps) }
    var useBrowserCookies by remember { mutableStateOf(prefs.useBrowserCookies) }
    var cookiesBrowser by remember { mutableStateOf(prefs.cookiesBrowser) }
    var cookiesFilePath by remember { mutableStateOf(prefs.cookiesFilePath) }
    var watchClipboard by remember { mutableStateOf(prefs.watchClipboard) }

    var isDownloading by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("מוכן") }
    var progress by remember { mutableStateOf(0f) }
    var progressLabel by remember { mutableStateOf("0.0%") }
    var logs by remember { mutableStateOf(listOf<String>()) }
    var process by remember { mutableStateOf<Process?>(null) }
    var cancelRequested by remember { mutableStateOf(false) }
    var lastClipboardText by remember { mutableStateOf("") }
    var pendingClipboardUrl by remember { mutableStateOf<String?>(null) }

    fun pushLog(msg: String) {
        logs = (logs + msg).takeLast(250)
    }

    fun saveCurrentPrefs() {
        prefs = AppPrefs(
            outputDir = outputDir,
            sourceType = sourceType,
            mode = mode,
            videoQuality = videoQuality,
            videoContainer = videoContainer,
            audioQuality = audioQuality,
            audioFormat = audioFormat,
            separatePlaylistFolder = separatePlaylistFolder,
            exactTitle = exactTitle,
            embedCover = embedCover,
            embedMetadata = embedMetadata,
            archive = archive,
            useAccelerator = useAccelerator,
            parallelParts = parallelParts,
            speedLimitMbps = speedLimit,
            useBrowserCookies = useBrowserCookies,
            cookiesBrowser = cookiesBrowser,
            cookiesFilePath = cookiesFilePath,
            watchClipboard = watchClipboard
        )
        savePrefs(prefs)
    }

    LaunchedEffect(Unit) {
        pushLog("האפליקציה עלתה בהצלחה")
    }

    LaunchedEffect(watchClipboard) {
        while (watchClipboard) {
            val clipText = readClipboardText()
            if (
                clipText.isNotBlank() &&
                clipText != lastClipboardText &&
                pendingClipboardUrl == null
            ) {
                val found = findYoutubeUrl(clipText)
                if (found != null) {
                    pendingClipboardUrl = found
                    pushLog("זוהה קישור YouTube ב-clipboard")
                }
                lastClipboardText = clipText
            }
            delay(1200)
        }
    }

    Scaffold(snackbarHost = { SnackbarHost(snackbars) }) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("YouTube Downloader", style = MaterialTheme.typography.headlineMedium)
            Text("עיצוב מודרני, בלי חיפוש, עם הורדת פלייליסט או שיר בודד", style = MaterialTheme.typography.bodyMedium)

            Card(colors = CardDefaults.cardColors()) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("מקור ויעד", style = MaterialTheme.typography.titleMedium)

                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("סוג:")
                        RadioButton(selected = sourceType == "playlist", onClick = { sourceType = "playlist" })
                        Text("פלייליסט")
                        RadioButton(selected = sourceType == "single", onClick = { sourceType = "single" })
                        Text("שיר בודד")
                    }

                    OutlinedTextField(
                        value = url,
                        onValueChange = { url = it },
                        label = { Text("קישור") },
                        modifier = Modifier.fillMaxWidth()
                    )

                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            val text = try {
                                Toolkit.getDefaultToolkit().systemClipboard.getData(DataFlavor.stringFlavor)?.toString().orEmpty()
                            } catch (_: Exception) {
                                ""
                            }
                            if (text.isNotBlank()) url = text
                        }) { Text("הדבק") }
                        TextButton(onClick = { url = "" }) { Text("נקה") }
                    }

                    OutlinedTextField(
                        value = outputDir,
                        onValueChange = { outputDir = it },
                        label = { Text("תיקיית יעד") },
                        modifier = Modifier.fillMaxWidth()
                    )

                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Button(onClick = {
                            pickDirectory(outputDir)?.let { outputDir = it }
                        }) { Text("בחר תיקייה") }
                        if (sourceType == "playlist") {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Checkbox(checked = separatePlaylistFolder, onCheckedChange = { separatePlaylistFolder = it })
                                Text("כל פלייליסט בתיקייה נפרדת")
                            }
                        }
                    }

                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = watchClipboard, onCheckedChange = { watchClipboard = it })
                        Text("מעקב Clipboard לזיהוי קישורי YouTube")
                    }
                }
            }

            Card {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("פורמט ואיכות", style = MaterialTheme.typography.titleMedium)
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        RadioButton(selected = mode == "video", onClick = { mode = "video" })
                        Text("וידאו")
                        RadioButton(selected = mode == "audio", onClick = { mode = "audio" })
                        Text("אודיו")
                    }

                    if (mode == "video") {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ChipGroup(
                                label = "איכות",
                                items = listOf("Best", "1080p", "720p", "480p"),
                                selected = videoQuality,
                                onSelected = { videoQuality = it }
                            )
                            ChipGroup(
                                label = "פורמט",
                                items = listOf("mp4", "mkv", "webm", "auto"),
                                selected = videoContainer,
                                onSelected = { videoContainer = it }
                            )
                        }
                    } else {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ChipGroup(
                                label = "איכות",
                                items = listOf("320", "192", "128"),
                                selected = audioQuality,
                                onSelected = { audioQuality = it }
                            )
                            ChipGroup(
                                label = "פורמט",
                                items = listOf("mp3", "m4a", "wav", "flac"),
                                selected = audioFormat,
                                onSelected = { audioFormat = it }
                            )
                        }
                    }

                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = exactTitle, onCheckedChange = { exactTitle = it })
                        Text("שם שיר מדויק")
                        Spacer(Modifier.width(10.dp))
                        Checkbox(checked = embedMetadata, onCheckedChange = { embedMetadata = it })
                        Text("Embed metadata")
                        Spacer(Modifier.width(10.dp))
                        Checkbox(checked = embedCover, onCheckedChange = { embedCover = it })
                        Text("תמונת עטיפה")
                    }
                }
            }

            Card {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("מהירות והורדה", style = MaterialTheme.typography.titleMedium)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = useAccelerator, onCheckedChange = { useAccelerator = it })
                        Text("האצה עם aria2c")
                        Spacer(Modifier.width(12.dp))
                        Checkbox(checked = archive, onCheckedChange = { archive = it })
                        Text("מניעת כפילויות")
                    }

                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Checkbox(checked = useBrowserCookies, onCheckedChange = { useBrowserCookies = it })
                        Text("השתמש ב-Cookies מהדפדפן (לפלייליסטים מוגבלים)")
                        if (useBrowserCookies) {
                            ChipGroup(
                                label = "דפדפן",
                                items = listOf("chrome", "safari", "file"),
                                selected = cookiesBrowser,
                                onSelected = { cookiesBrowser = it }
                            )
                            if (cookiesBrowser == "file") {
                                OutlinedTextField(
                                    value = cookiesFilePath,
                                    onValueChange = { cookiesFilePath = it },
                                    label = { Text("cookies.txt path") },
                                    modifier = Modifier.width(260.dp)
                                )
                                TextButton(onClick = {
                                    pickFile(cookiesFilePath)?.let { cookiesFilePath = it }
                                }) { Text("בחר קובץ") }
                            }
                        }
                    }

                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        OutlinedTextField(
                            value = parallelParts,
                            onValueChange = { parallelParts = it.filter(Char::isDigit).take(2) },
                            label = { Text("חלקים") },
                            modifier = Modifier.width(120.dp),
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                        OutlinedTextField(
                            value = speedLimit,
                            onValueChange = { speedLimit = it.filter { c -> c.isDigit() || c == '.' } },
                            label = { Text("MB/s (0=ללא)") },
                            modifier = Modifier.width(160.dp),
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal)
                        )
                    }

                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(enabled = !isDownloading, onClick = {
                            val playlistId = if (sourceType == "playlist") extractPlaylistId(url) else null
                            if (playlistId != null && playlistId.startsWith("RD", ignoreCase = true)) {
                                scope.launch {
                                    snackbars.showSnackbar("זהו Mix/Radio (RD...) שלא ניתן להורדה. שמור אותו לפלייליסט רגיל והשתמש בקישור החדש.")
                                }
                                return@Button
                            }

                            val targetUrl = if (sourceType == "playlist") {
                                playlistId?.let { "https://www.youtube.com/playlist?list=$it" }.orEmpty()
                            } else {
                                url.trim()
                            }

                            val validationError = when {
                                sourceType == "playlist" && targetUrl.isBlank() -> "צריך קישור פלייליסט תקין עם list="
                                targetUrl.isBlank() -> "צריך להכניס קישור"
                                outputDir.isBlank() -> "צריך לבחור תיקיית יעד"
                                else -> null
                            }

                            if (validationError != null) {
                                scope.launch { snackbars.showSnackbar(validationError) }
                            } else {
                                Files.createDirectories(Paths.get(outputDir))
                                saveCurrentPrefs()

                                isDownloading = true
                                cancelRequested = false
                                status = "מוריד..."
                                progress = 0f
                                progressLabel = "0.0%"
                                logs = emptyList()

                                scope.launch(Dispatchers.IO) {
                                    val result = runDownload(
                                        targetUrl = targetUrl,
                                        sourceType = sourceType,
                                        outputDir = outputDir,
                                        mode = mode,
                                        videoQuality = videoQuality,
                                        videoContainer = videoContainer,
                                        audioQuality = audioQuality,
                                        audioFormat = audioFormat,
                                        exactTitle = exactTitle,
                                        separatePlaylistFolder = separatePlaylistFolder,
                                        embedMetadata = embedMetadata,
                                        embedCover = embedCover,
                                        archive = archive,
                                        useAccelerator = useAccelerator,
                                        parallelParts = parallelParts.ifBlank { "8" },
                                        speedLimit = speedLimit,
                                        useBrowserCookies = useBrowserCookies,
                                        cookiesBrowser = cookiesBrowser,
                                        cookiesFilePath = cookiesFilePath,
                                        isCancelled = { cancelRequested },
                                        onProcess = { p -> ui { process = p } },
                                        onLog = { msg -> ui { pushLog(msg) } },
                                        onProgress = { overall, label ->
                                            ui {
                                                progress = overall
                                                progressLabel = label
                                            }
                                        },
                                        onStatus = { s -> ui { status = s } },
                                    )
                                    ui {
                                        process = null
                                        isDownloading = false
                                        when (result) {
                                            DownloadResult.SUCCESS -> {
                                                status = "הסתיים"
                                                progress = 1f
                                                progressLabel = "100.0%"
                                            }
                                            DownloadResult.FAILED -> {
                                                status = "נכשל"
                                                if (progress >= 1f) {
                                                    progress = 0f
                                                    progressLabel = "0.0%"
                                                }
                                            }
                                            DownloadResult.CANCELLED -> {
                                                status = "נעצר"
                                            }
                                        }
                                    }
                                }
                            }
                        }) { Text("התחל הורדה") }

                        Button(enabled = isDownloading, onClick = {
                            cancelRequested = true
                            process?.let { p ->
                                p.destroy()
                                try {
                                    p.toHandle().descendants().forEach { it.destroyForcibly() }
                                } catch (_: Exception) {
                                }
                            }
                            status = "נעצר"
                            pushLog("ההורדה נעצרה")
                        }) { Text("עצור") }

                        TextButton(onClick = {
                            if (outputDir.isNotBlank()) {
                                try {
                                    Desktop.getDesktop().open(File(outputDir))
                                } catch (_: Exception) {
                                }
                            }
                        }) { Text("פתח תיקייה") }
                    }

                    LinearProgressIndicator(progress = progress, modifier = Modifier.fillMaxWidth())
                    Text("$status  •  $progressLabel")
                }
            }

            Card {
                Column(Modifier.fillMaxWidth().padding(14.dp)) {
                    Text("יומן", style = MaterialTheme.typography.titleMedium)
                    Spacer(Modifier.height(6.dp))
                    Text(logs.takeLast(12).joinToString("\n"))
                }
            }
        }
    }

    if (pendingClipboardUrl != null) {
        AlertDialog(
            onDismissRequest = { pendingClipboardUrl = null },
            title = { Text("נמצא קישור YouTube") },
            text = { Text("זוהה קישור חדש בלוח. לפתוח אותו בתוך התוכנה?") },
            confirmButton = {
                Button(onClick = {
                    val detected = pendingClipboardUrl.orEmpty()
                    url = detected
                    sourceType = if (extractPlaylistId(detected) != null) "playlist" else "single"
                    pendingClipboardUrl = null
                }) {
                    Text("כן, פתח")
                }
            },
            dismissButton = {
                TextButton(onClick = { pendingClipboardUrl = null }) {
                    Text("לא עכשיו")
                }
            }
        )
    }
}

@Composable
private fun ChipGroup(label: String, items: List<String>, selected: String, onSelected: (String) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("$label:")
        items.forEach { item ->
            FilterChip(
                selected = selected == item,
                onClick = { onSelected(item) },
                label = { Text(item) }
            )
        }
    }
}

private fun runDownload(
    targetUrl: String,
    sourceType: String,
    outputDir: String,
    mode: String,
    videoQuality: String,
    videoContainer: String,
    audioQuality: String,
    audioFormat: String,
    exactTitle: Boolean,
    separatePlaylistFolder: Boolean,
    embedMetadata: Boolean,
    embedCover: Boolean,
    archive: Boolean,
    useAccelerator: Boolean,
    parallelParts: String,
    speedLimit: String,
    useBrowserCookies: Boolean,
    cookiesBrowser: String,
    cookiesFilePath: String,
    isCancelled: () -> Boolean,
    onProcess: (Process) -> Unit,
    onLog: (String) -> Unit,
    onProgress: (Float, String) -> Unit,
    onStatus: (String) -> Unit,
): DownloadResult {
    val yt = findBinary("yt-dlp") ?: run {
        onLog("ERROR: yt-dlp לא נמצא")
        onStatus("נכשל")
        return DownloadResult.FAILED
    }

    val cmd = mutableListOf(
        yt,
        "--newline",
        "--progress",
        "--no-warnings",
        "-o",
        outputTemplate(outputDir, sourceType, exactTitle, separatePlaylistFolder),
    )

    if (sourceType == "playlist") cmd += "--yes-playlist" else cmd += "--no-playlist"
    if (archive) cmd += listOf("--download-archive", Paths.get(outputDir, ".download_archive.txt").toString())
    if (embedMetadata) cmd += "--embed-metadata"

    speedLimit.toFloatOrNull()?.let { if (it > 0f) cmd += listOf("--limit-rate", "${it}M") }

    if (useAccelerator) {
        val aria = findBinary("aria2c")
        if (aria != null) {
            val parts = parallelParts.ifBlank { "8" }
            val args = "aria2c:-x$parts -s$parts -k1M --file-allocation=none"
            cmd += listOf("--downloader", "aria2c", "--downloader-args", args)
        } else {
            onLog("WARNING: aria2c לא מותקן. משתמש בהורדה רגילה")
        }
    }

    if (mode == "audio") {
        if (findBinary("ffmpeg") == null) {
            onLog("ERROR: ffmpeg חסר. התקן: brew install ffmpeg")
            onStatus("נכשל")
            return DownloadResult.FAILED
        }
        cmd += listOf(
            "-x",
            "--audio-format", audioFormat,
            "--audio-quality", audioQualityFlag(audioQuality)
        )
        if (embedCover) {
            cmd += listOf("--write-thumbnail", "--convert-thumbnails", "jpg", "--embed-thumbnail")
        }
    } else {
        cmd += listOf("-f", videoFormatByQuality(videoQuality))
        if (videoContainer != "auto") cmd += listOf("--merge-output-format", videoContainer)
    }

    // Helps with YouTube playlists that are restricted/unviewable without account context.
    cmd += listOf("--extractor-args", "youtube:player_client=android,web")
    cmd += targetUrl
    fun runOnce(command: List<String>): Pair<Int, List<String>> {
        val pb = ProcessBuilder(command)
        pb.redirectErrorStream(true)
        val proc = pb.start()
        onProcess(proc)

        var totalItems = if (sourceType == "single") 1 else 0
        var currentItem = if (sourceType == "single") 1 else 0
        val errorLines = mutableListOf<String>()

        proc.inputStream.bufferedReader().useLines { lines ->
            lines.forEach { line ->
                parseItemProgress(line)?.let { (idx, total) ->
                    currentItem = idx
                    totalItems = total
                    onStatus("מוריד פריט $idx/$total")
                    return@forEach
                }
                parsePercent(line)?.let { pct ->
                    if (totalItems <= 0) {
                        totalItems = 1
                        currentItem = 1
                    }
                    val overall = ((currentItem - 1) + (pct / 100f)) / totalItems
                    val label = "${"%.1f".format(overall * 100f)}%  ($currentItem/$totalItems)"
                    onProgress(overall.coerceIn(0f, 1f), label)
                    return@forEach
                }
                if (line.startsWith("ERROR:") || line.startsWith("WARNING:")) {
                    onLog(line)
                    errorLines += line
                }
            }
        }
        val code = proc.waitFor()
        return code to errorLines
    }

    fun withBrowserCookies(command: List<String>, browser: String): List<String> {
        val c = command.toMutableList()
        c.addAll(c.size - 1, listOf("--cookies-from-browser", browser))
        return c
    }

    fun withCookiesFile(command: List<String>, path: String): List<String> {
        val c = command.toMutableList()
        c.addAll(c.size - 1, listOf("--cookies", path))
        return c
    }

    val attempts = mutableListOf<Pair<String, List<String>>>()
    if (useBrowserCookies) {
        when (cookiesBrowser) {
            "file" -> {
                if (cookiesFilePath.isNotBlank()) {
                    attempts += "cookies file" to withCookiesFile(cmd, cookiesFilePath)
                } else {
                    onLog("WARNING: לא נבחר קובץ cookies, ממשיך בלי cookies")
                    attempts += "no cookies" to cmd
                }
            }
            "safari" -> {
                attempts += "safari cookies" to withBrowserCookies(cmd, "safari")
                attempts += "chrome fallback" to withBrowserCookies(cmd, "chrome")
                attempts += "no cookies fallback" to cmd
            }
            else -> {
                attempts += "chrome cookies" to withBrowserCookies(cmd, "chrome")
                attempts += "no cookies fallback" to cmd
            }
        }
    } else {
        attempts += "no cookies" to cmd
    }

    var lastCode = 1
    for ((attemptName, attemptCmd) in attempts) {
        if (isCancelled()) return DownloadResult.CANCELLED
        onLog("מריץ yt-dlp ($attemptName)...")
        val (code, errors) = runOnce(attemptCmd)
        if (isCancelled()) return DownloadResult.CANCELLED
        lastCode = code
        if (code == 0) return DownloadResult.SUCCESS

        val permissionDenied = errors.any { it.contains("Operation not permitted", ignoreCase = true) }
        if (permissionDenied && attemptName.contains("safari", ignoreCase = true)) {
            onLog("WARNING: אין הרשאה ל-Safari cookies. מומלץ לעבור ל-Chrome או cookies.txt")
        }
        val unviewable = errors.any { it.contains("unviewable", ignoreCase = true) }
        if (unviewable) {
            onLog("WARNING: הפלייליסט מוגבל/לא זמין למשתמש הנוכחי")
        }
    }

    onStatus("נכשל")
    onLog("ERROR: קוד יציאה $lastCode")
    return DownloadResult.FAILED
}

private fun outputTemplate(outputDir: String, sourceType: String, exactTitle: Boolean, separatePlaylistFolder: Boolean): String {
    val titlePart = if (exactTitle) "%(title)s" else "%(playlist_index)03d - %(title)s"
    return if (sourceType == "playlist" && separatePlaylistFolder) {
        Paths.get(outputDir, "%(playlist_title)s", "$titlePart.%(ext)s").toString()
    } else {
        Paths.get(outputDir, "$titlePart.%(ext)s").toString()
    }
}

private fun parseItemProgress(line: String): Pair<Int, Int>? {
    val m = Regex("\\[download\\]\\s+Downloading item\\s+(\\d+)\\s+of\\s+(\\d+)").find(line) ?: return null
    return (m.groupValues[1].toIntOrNull() ?: return null) to (m.groupValues[2].toIntOrNull() ?: return null)
}

private fun parsePercent(line: String): Float? {
    val m = Regex("\\[download\\]\\s+(\\d{1,3}(?:\\.\\d+)?)%", RegexOption.IGNORE_CASE).find(line) ?: return null
    return m.groupValues[1].toFloatOrNull()
}

private fun audioQualityFlag(q: String): String = when (q) {
    "320" -> "0"
    "192" -> "4"
    "128" -> "6"
    else -> "0"
}

private fun videoFormatByQuality(q: String): String = when (q) {
    "Best" -> "bv*+ba/b"
    "1080p" -> "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
    "720p" -> "bestvideo[height<=720]+bestaudio/best[height<=720]"
    "480p" -> "bestvideo[height<=480]+bestaudio/best[height<=480]"
    else -> "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
}

private fun extractPlaylistId(url: String): String? {
    return try {
        val parsed = java.net.URI(url)
        val query = parseQuery(parsed.query ?: "")
        query["list"]?.firstOrNull()
    } catch (_: Exception) {
        null
    }
}

private fun parseQuery(query: String): Map<String, List<String>> {
    if (query.isBlank()) return emptyMap()
    return query.split("&")
        .mapNotNull {
            val parts = it.split("=", limit = 2)
            if (parts.isEmpty()) null else parts[0] to parts.getOrElse(1) { "" }
        }
        .groupBy({ it.first }, { java.net.URLDecoder.decode(it.second, "UTF-8") })
}

private fun readClipboardText(): String {
    return try {
        Toolkit.getDefaultToolkit().systemClipboard
            .getData(DataFlavor.stringFlavor)
            ?.toString()
            ?.trim()
            .orEmpty()
    } catch (_: Exception) {
        ""
    }
}

private fun findYoutubeUrl(text: String): String? {
    val regex = Regex("""https?://(?:www\.)?(?:youtube\.com|youtu\.be)[^\s]+""", RegexOption.IGNORE_CASE)
    return regex.find(text)?.value
}

private fun findBinary(name: String): String? {
    val path = System.getenv("PATH") ?: return null
    path.split(File.pathSeparator).forEach { dir ->
        val file = File(dir, name)
        if (file.exists() && file.canExecute()) return file.absolutePath
    }
    return null
}

private fun loadPrefs(): AppPrefs {
    return try {
        if (!Files.exists(PREFS_PATH)) return AppPrefs()
        Json.decodeFromString<AppPrefs>(Files.readString(PREFS_PATH))
    } catch (_: Exception) {
        AppPrefs()
    }
}

private fun savePrefs(prefs: AppPrefs) {
    try {
        Files.writeString(PREFS_PATH, Json { prettyPrint = true }.encodeToString(AppPrefs.serializer(), prefs))
    } catch (_: Exception) {
    }
}

private fun pickDirectory(initial: String): String? {
    return try {
        System.setProperty("apple.awt.fileDialogForDirectories", "true")
        val dialog = FileDialog(null as Frame?, "בחר תיקייה", FileDialog.LOAD)
        if (initial.isNotBlank()) dialog.directory = initial
        dialog.isVisible = true
        val dir = dialog.directory
        val file = dialog.file
        if (dir != null && file != null) File(dir, file).absolutePath else null
    } catch (_: Exception) {
        null
    }
}

private fun pickFile(initial: String): String? {
    return try {
        val dialog = FileDialog(null as Frame?, "בחר cookies.txt", FileDialog.LOAD)
        if (initial.isNotBlank()) {
            val initialFile = File(initial)
            dialog.directory = initialFile.parent
            dialog.file = initialFile.name
        }
        dialog.isVisible = true
        val dir = dialog.directory
        val file = dialog.file
        if (dir != null && file != null) File(dir, file).absolutePath else null
    } catch (_: Exception) {
        null
    }
}

private fun ui(block: () -> Unit) {
    EventQueue.invokeLater(block)
}
