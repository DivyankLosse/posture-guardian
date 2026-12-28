plugins { kotlin("jvm"); kotlin("plugin.compose"); kotlin("plugin.serialization"); id("org.jetbrains.compose") }

// -Pwindows collects the files for the Windows build instead of this computer's.
val windows = providers.gradleProperty("windows").isPresent

dependencies {
    implementation(if (windows) compose.desktop.windows_x64 else compose.desktop.currentOs)
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
    implementation("net.java.dev.jna:jna-platform:5.19.1")
    testImplementation(kotlin("test"))
}

kotlin { compilerOptions { jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17 } }
java { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }

sourceSets.main {
    kotlin.srcDirs("src", "../core", "../desktop")
    resources.srcDirs("../../design/fonts", "../../apple/Resources/Keel", "resources")
    resources.exclude("*.icns", "*.md")
}

sourceSets.test { kotlin.srcDir("test") }
tasks.test { useJUnitPlatform(); environment("DATA_FOLDER", temporaryDir.path) }

compose.desktop.application { mainClass = "keel.MainKt" }

tasks.register<Sync>("collect") {
    from(tasks.jar, configurations.runtimeClasspath)
    into(layout.buildDirectory.dir("collect"))
}
