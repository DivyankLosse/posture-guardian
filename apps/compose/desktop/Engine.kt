package core

import kotlinx.serialization.json.*
import java.awt.EventQueue
import java.io.BufferedWriter
import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** Runs the engine helper, which opens the camera and measures. Messages are JSON lines over its standard input and output. */
class Engine(app: String, onMessage: (String, JsonObject) -> Unit, onExit: () -> Unit) : Link {
    private val process: Process
    private val input: BufferedWriter
    private val writer = Executors.newSingleThreadExecutor { Thread(it, "engine writer").apply { isDaemon = true } }
    @Volatile private var closing = false

    init {
        val home = System.getProperty("engine.home")?.let(::File)
        val command = when {
            System.getenv("ENGINE_SCRIPT") != null -> listOf(System.getenv("ENGINE_PYTHON"), System.getenv("ENGINE_SCRIPT"))
            windows -> listOf(File(home, "python.exe").path, "-X", "utf8", File(home, "apps/engine/host.py").path)
            else -> listOf(File(home, "engine-host").path)
        }
        process = ProcessBuilder(command + app + "--camera").redirectError(File(folder(app.replaceFirstChar(Char::uppercase)), "engine-log.txt")).apply {
            System.getenv("DATA_FOLDER")?.let { environment()["LOCALAPPDATA"] = it }
        }.start()
        input = process.outputStream.bufferedWriter()
        Thread({
            runCatching {
                process.inputStream.bufferedReader().forEachLine { line ->
                    val message = runCatching { Json.parseToJsonElement(line).jsonObject }.getOrNull() ?: return@forEachLine
                    val type = message["type"]!!.jsonPrimitive.content
                    EventQueue.invokeLater { if (!closing) onMessage(type, message) }
                }
            }
            EventQueue.invokeLater { if (!closing) onExit() }
        }, "engine reader").apply { isDaemon = true; start() }
    }

    override fun send(command: String, vararg fields: Pair<String, Any?>) {
        val line = buildJsonObject {
            put("cmd", command)
            fields.forEach { (key, value) -> put(key, when (value) { is Number -> JsonPrimitive(value); is Boolean -> JsonPrimitive(value); else -> JsonPrimitive(value as String?) }) }
        }.toString()
        writer.execute { runCatching { input.write(line); input.newLine(); input.flush() } }
    }

    /** Ends the helper, which saves the session before leaving. */
    override fun close() {
        closing = true
        writer.execute { runCatching { input.close() } }
        writer.shutdown()
        writer.awaitTermination(1, TimeUnit.SECONDS)
        if (!process.waitFor(3, TimeUnit.SECONDS)) process.destroyForcibly()
    }
}
