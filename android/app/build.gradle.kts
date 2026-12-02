import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

android {
    namespace = "io.github.dutrairs.euterpes"
    compileSdk = 36
    buildToolsVersion = "36.0.0"

    defaultConfig {
        applicationId = "io.github.dutrairs.euterpes"
        minSdk = 26
        targetSdk = 36 // Android 16: what Play asks of a new app
        // The program's one version, from euterpes/__init__.py: 0.9.0 is code 900, 1.2.3 is 10203.
        val version = Regex("""__version__ = "([^"]+)"""")
            .find(rootDir.resolve("../euterpes/__init__.py").readText())!!.groupValues[1]
        val (major, minor, patch) = version.split(".").map { part -> part.takeWhile(Char::isDigit).toInt() }
        versionCode = major * 10000 + minor * 100 + patch
        versionName = version

        ndk {
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    sourceSets {
        getByName("main") {
            res.srcDir(layout.buildDirectory.dir("generated/euterpesRes"))
        }
    }
}

val repoRoot = layout.projectDirectory.dir("../..")

// Bundle the repository's Python package into the APK, without the desktop interface (Qt) and
// the adapters for desktop audio, MIDI and programs, which have no Android builds. It is copied
// into a generated directory first: pointing Chaquopy's srcDir at the repository root would make
// it a task input holding other tasks' outputs, which Gradle 8 rejects.
val pySrcDir = layout.buildDirectory.dir("generated/pythonSrc")
val bundlePython by tasks.registering(Copy::class) {
    from(repoRoot)
    include("euterpes/**")
    exclude(
        "**/__pycache__/**",
        "**/*.pyc",
        "euterpes/ui/**",
        "euterpes/adapters/**",
        "euterpes/app.py",
        "euterpes/__main__.py",
        "euterpes/cli.py",
        "euterpes/cli_tools.py",
        "euterpes/settings.py",
        "euterpes/resources/icon.ico",
    )
    into(pySrcDir)
}

// The same music font the desktop uses, as an Android resource. The icon is adaptive, made from
// the desktop's drawing by tools/make_icon.py into res/ (drawable/ and mipmap-anydpi-v26/).
val euterpesRes = layout.buildDirectory.dir("generated/euterpesRes")
val bundleResources by tasks.registering(Sync::class) {
    from(repoRoot.file("euterpes/resources/fonts/Bravura.otf")) {
        rename { "bravura.otf" }
        into("font")
    }
    into(euterpesRes)
}
tasks.named("preBuild") { dependsOn(bundleResources) }

// Chaquopy's pip runs on a Python of the computer's, 3.9 to 3.13. Where the default `python`
// is another, say which in android/local.properties (euterpes.buildPython=...) or with
// -Peuterpes.buildPython=...
val localProperties = Properties().apply {
    rootDir.resolve("local.properties").takeIf { it.isFile }?.inputStream()?.use(::load)
}
val buildPythonPath = (findProperty("euterpes.buildPython") as String?)
    ?: localProperties.getProperty("euterpes.buildPython")

chaquopy {
    defaultConfig {
        version = "3.13" // 3.13 or later: wheels for older Pythons are not 16 KB aligned
        buildPythonPath?.let { buildPython(it) }
        // LAME, for MP3 export: Chaquopy's index has it built for Android.
        pip { install("lameenc==1.7.0") }
        // The bundled resources (seed library, SMuFL metrics, pictures) are read as files.
        extractPackages("euterpes")
    }
    sourceSets {
        getByName("main") {
            srcDir(pySrcDir)
        }
    }
}

afterEvaluate {
    tasks.matching { it.name.endsWith("PythonSources") }.configureEach {
        dependsOn(bundlePython)
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2") // the YIN port, checked on the computer
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.activity:activity-compose:1.10.0")

    implementation(platform("androidx.compose:compose-bom:2025.01.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.material3:material3")
}
