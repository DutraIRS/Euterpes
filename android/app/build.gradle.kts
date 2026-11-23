plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

android {
    namespace = "io.github.dutrairs.euterpes"
    compileSdk = 35
    buildToolsVersion = "36.0.0"

    defaultConfig {
        applicationId = "io.github.dutrairs.euterpes"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"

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
        "euterpes/resources/quest/**",
        "euterpes/resources/icon.ico",
    )
    into(pySrcDir)
}

// The same music font and program icon the desktop uses, as Android resources.
val euterpesRes = layout.buildDirectory.dir("generated/euterpesRes")
val bundleResources by tasks.registering(Copy::class) {
    from(repoRoot.file("euterpes/resources/fonts/Bravura.otf")) {
        rename { "bravura.otf" }
        into("font")
    }
    from(repoRoot.file("euterpes/resources/icon-256.png")) {
        rename { "ic_launcher.png" }
        into("mipmap-xxxhdpi")
    }
    into(euterpesRes)
}
tasks.named("preBuild") { dependsOn(bundleResources) }

chaquopy {
    defaultConfig {
        version = "3.12"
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
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.activity:activity-compose:1.10.0")

    implementation(platform("androidx.compose:compose-bom:2025.01.01"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.material3:material3")
}
