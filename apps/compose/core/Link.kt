package core

/** What an app model talks to: the engine helper on a computer, or the phone's own store. */
interface Link {
    fun send(command: String, vararg fields: Pair<String, Any?>)
    fun close()
}
