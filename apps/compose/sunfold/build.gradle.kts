plugins { kotlin("jvm"); kotlin("plugin.compose"); kotlin("plugin.serialization"); id("org.jetbrains.compose") }

// -Pwindows collects the files for the Windows build instead of this computer's.
val windows = providers.gradleProperty("windows").isPresent

val drawings = layout.buildDirectory.dir("drawings")
val copyDrawings = tasks.register<Sync>("copyDrawings") {
    val names = (groovy.json.JsonSlurper().parse(file("../../design/drawings.json")) as Map<*, *>).values + listOf("welcome-v2", "seated-v2")
    from("../../../docs/design/instructor/web") { include(names.map { "$it.webp" }); rename { "concept-$it" } }
    from("../../design/onboarding.json")
    into(drawings)
}
tasks.processResources { dependsOn(copyDrawings) }

dependencies {
    implementation(if (windows) compose.desktop.windows_x64 else compose.desktop.currentOs)
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
    implementation("net.java.dev.jna:jna-platform:5.19.1")
    testImplementation(kotlin("test"))
}

kotlin { compilerOptions { jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17 } }
java { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }

sourceSets.main {
    kotlin.srcDirs("src", "desktop", "../core", "../desktop")
    resources.srcDirs("../../design/fonts", "../../apple/Resources/Sunfold", "resources")
    resources.srcDir(drawings)
    resources.exclude("*.icns", "*.md")
}

sourceSets.test { kotlin.srcDir("test") }
tasks.test { useJUnitPlatform() }

compose.desktop.application { mainClass = "sunfold.MainKt" }

tasks.register<Sync>("collect") {
    from(tasks.jar, configurations.runtimeClasspath)
    into(layout.buildDirectory.dir("collect"))
}
