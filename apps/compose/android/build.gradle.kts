// Sunfold for Android phones. Shares its screens' parts and behaviour with the Windows app.
plugins { id("com.android.application"); kotlin("plugin.compose"); kotlin("plugin.serialization") }

// Everything the app reads while running: landscapes, title fonts, poses and the instructor drawings.
abstract class Pictures : Sync() { @get:OutputDirectory abstract val folder: DirectoryProperty }
val pictures = tasks.register<Pictures>("pictures") {
    folder = layout.buildDirectory.dir("pictures"); into(folder)
    val names = (groovy.json.JsonSlurper().parse(file("../../design/drawings.json")) as Map<*, *>).values + listOf("welcome-v2", "seated-v2")
    from("../../../docs/design/instructor/web") { include(names.map { "$it.webp" }); rename { "concept-$it" } }
    from("../../apple/Resources/Sunfold") { include("*.webp", "sky.json") }
    from("../../design/fonts") { include("sunfold-*.ttf", "OFL-Ysabeau.txt") }
    from("../../design/library.json", "../../design/onboarding.json")
}

android {
    namespace = "local.sunfold.phone"
    compileSdk = 37
    defaultConfig { applicationId = "local.sunfold.phone"; minSdk = 26; targetSdk = 36; versionCode = 2; versionName = "0.2.0"
        manifestPlaceholders["name"] = (groovy.json.JsonSlurper().parse(file("../../design/names.json")) as Map<*, *>)["sunfold"] as String
    }
    // Signed with this computer's debug key: fine for trying it out, not for a store.
    buildTypes { release { signingConfig = signingConfigs.getByName("debug"); isMinifyEnabled = true; isShrinkResources = true; proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt")) } }
    sourceSets.getByName("main") {
        manifest.srcFile("AndroidManifest.xml"); res.directories.add("res")
        kotlin.directories.addAll(listOf("src", "../core", "../sunfold/src", "../sunfold/phone"))
    }
    androidResources { noCompress += "webp" }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    lint { checkReleaseBuilds = false }
}
androidComponents.onVariants { it.sources.assets?.addGeneratedSourceDirectory(pictures, Pictures::folder) }
kotlin { compilerOptions { jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17 } }

dependencies {
    implementation("androidx.compose.foundation:foundation:1.12.1")
    implementation("androidx.activity:activity-compose:1.12.4")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
}
