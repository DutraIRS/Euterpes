import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.chaquo.python")
}

val localProperties = Properties().apply {
    rootDir.resolve("local.properties").takeIf { it.isFile }?.inputStream()?.use(::load)
}
val emulatorSetting = (findProperty("euterpes.x86") as String?)
    ?: localProperties.getProperty("euterpes.x86")
val emulatorAbi = emulatorSetting == "true" || emulatorSetting == "only"

android {
    namespace = "io.github.dutrairs.euterpes"
    compileSdk = 36
    buildToolsVersion = "36.0.0"

    defaultConfig {
        applicationId = "io.github.dutrairs.euterpes"
        minSdk = 26
        targetSdk = 36
        // The program's one version, from euterpes/__init__.py: 0.9.0 is code 900, 1.2.3 is 10203.
        val version = Regex("""__version__ = "([^"]+)"""")
            .find(rootDir.resolve("../euterpes/__init__.py").readText())!!.groupValues[1]
        val (major, minor, patch) = version.split(".").map { part -> part.takeWhile(Char::isDigit).toInt() }
        versionCode = major * 10000 + minor * 100 + patch
        versionName = version

        // Phones are arm64. x86_64, for the emulator, only where android/local.properties says
        // euterpes.x86=true (or =only, for an emulator build of half the size, without arm64):
        // numpy's OpenBLAS for x86_64 is not 16 KB aligned, so no release has it.
        ndk {
            if (emulatorSetting != "only") abiFilters += "arm64-v8a"
            if (emulatorAbi) abiFilters += "x86_64"
        }
    }

    // The upload key Google Play checks bundles with, named in android/local.properties (never
    // committed): euterpes.upload.storeFile, .storePassword, .keyAlias and .keyPassword. Without
    // them a release bundle is built unsigned, as on CI.
    val upload = localProperties.getProperty("euterpes.upload.storeFile")?.let { store ->
        signingConfigs.create("upload") {
            storeFile = file(store)
            storePassword = localProperties.getProperty("euterpes.upload.storePassword")
            keyAlias = localProperties.getProperty("euterpes.upload.keyAlias") ?: "upload"
            keyPassword = localProperties.getProperty("euterpes.upload.keyPassword") ?: storePassword
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (upload != null) signingConfig = upload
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

    // homr's models, installed with the app from Google Play (models/build.gradle.kts).
    assetPacks += listOf(":models")

    sourceSets {
        getByName("main") {
            res.srcDir(layout.buildDirectory.dir("generated/euterpesRes"))
        }
        // An APK carries no asset packs, so a debug APK has the models as its own assets, where
        // the pack would put them: every build can Scan, not only what Google Play installs.
        getByName("debug") {
            assets.srcDir(rootDir.resolve("models/src/main/assets"))
        }
    }
}

val repoRoot = layout.projectDirectory.dir("../..")
val lameWheels = rootProject.layout.buildDirectory.dir("lame-wheels")
// The private rebuilt LAME wheel retains Chaquopy's android_21 tag but targets API 26.
require((android.defaultConfig.minSdk ?: 0) >= 26) { "The rebuilt LAME library requires API 26" }

// Bundle the repository's Python package into the APK, without the desktop interface (Qt) and
// the adapters for desktop audio, MIDI and programs, which have no Android builds. It is copied
// into a generated directory first: pointing Chaquopy's srcDir at the repository root would make
// it a task input holding other tasks' outputs, which Gradle 8 rejects.
val pySrcDir = layout.buildDirectory.dir("generated/pythonSrc")
val bundlePython by tasks.registering(Sync::class) { // a file left out leaves the app too
    // Each source's patterns in its own spec: a pattern of the task's own would filter both.
    from(repoRoot) {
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
            // The desktop's icons: the app has its own (res/). The music font stays, though the app
            // draws with a copy of its own: the metre on a scanned page is compared with its figures.
            "euterpes/resources/icon.ico",
            "euterpes/resources/icon-256.png",
            "euterpes/resources/icons/**/*.svg",
        )
    }
    // One adapter has no desktop library in it: the listener to sound files, numpy and the
    // standard library's WAV reader (the app decodes other recordings to WAV with Android's).
    from(repoRoot) {
        include("euterpes/adapters/__init__.py", "euterpes/adapters/sound_files.py")
    }
    into(pySrcDir)
    // homr, which reads printed music (AGPL 3, as on the desktop), from the repository's virtual
    // environment; its training code is left behind. Its cv2 and onnxruntime are the app's own
    // (src/main/python), handing each call to OpenCV's and ONNX Runtime's Android libraries.
    // typing_extensions, one file of pure Python, comes with it: homr imports it. RapidOCR, which
    // reads a page's words, comes too, with omegaconf and PyYAML's pure Python, which it reads its
    // settings with; not its models (they are in the asset pack, beside homr's) nor the engines it
    // does not run. Its pyclipper, shapely and colorlog are the app's own; requests and tqdm are
    // stood in for by mobile_scan, as homr's are.
    from(fileTree(repoRoot.dir(".venv")).matching {
        include(
            "**/site-packages/homr/**",
            "**/site-packages/typing_extensions.py",
            "**/site-packages/rapidocr/**",
            "**/site-packages/omegaconf/**",
            "**/site-packages/yaml/**",
        )
    }) {
        exclude(
            "**/__pycache__/**",
            "**/*.pyc",
            "**/*.pyd",
            "**/*.so",
            "**/homr/training/**",
            "**/rapidocr/models/**",
            "**/rapidocr/inference_engine/mnn/**",
            "**/rapidocr/inference_engine/openvino/**",
            "**/rapidocr/inference_engine/paddle/**",
            "**/rapidocr/inference_engine/pytorch/**",
            "**/rapidocr/inference_engine/tensorrt/**",
        )
        eachFile { path = path.substringAfter("site-packages/") }
        includeEmptyDirs = false
    }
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

// Chaquopy requires the build Python to match the app's Python version. Where the default
// Python is another, say which in android/local.properties (euterpes.buildPython=...) or with
// -Peuterpes.buildPython=...
val buildPythonPath = (findProperty("euterpes.buildPython") as String?)
    ?: localProperties.getProperty("euterpes.buildPython")

chaquopy {
    defaultConfig {
        version = "3.13"
        buildPythonPath?.let { buildPython(it) }
        // Use the locally rebuilt 16 KB-aligned LAME wheel, not the older index wheel.
        pip {
            options("--no-index", "--find-links", lameWheels.get().asFile.absolutePath)
            install("lameenc==1.7.0")
            install("chaquopy-lame==3.100")
            // What homr reads a picture with (android/fetch_wheels.py puts them beside LAME's).
            install("numpy==1.26.2")
            install("pillow==11.0.0")
            // A LaTeX block's formulas, written as MathML for the web view to draw.
            install("latex2mathml==3.81.1")
        }
        // The bundled resources (seed library, SMuFL metrics, pictures) are read as files, and
        // latex2mathml and RapidOCR read their tables and settings from beside their code.
        extractPackages("euterpes", "latex2mathml", "rapidocr")
    }
    sourceSets {
        getByName("main") {
            srcDir(pySrcDir)
        }
    }
}

// The asset pack of a bundle, and a debug APK's own assets, need the models put in place.
tasks.matching {
    (it.name.startsWith("assetPack") && it.name.endsWith("PreBundleTask")) ||
        it.name == "mergeDebugAssets"
}.configureEach {
    dependsOn(":models:placeModels")
}

afterEvaluate {
    tasks.matching { it.name.endsWith("PythonSources") }.configureEach {
        dependsOn(bundlePython)
    }
    val installed = layout.buildDirectory.dir("python/pip")
    tasks.matching { it.name.startsWith("install") && it.name.endsWith("PythonRequirements") }
        .configureEach {
            inputs.dir(lameWheels)
            // numpy's own tests, its Fortran wrapper and its type stubs are never run on a phone.
            doLast {
                fileTree(installed) {
                    include("**/numpy/**/tests/**", "**/numpy/f2py/**", "**/numpy/**/*.pyi")
                }.forEach { it.delete() }
            }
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

    // Reading a photographed page: homr's models and image steps, the desktop's versions.
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.32.0")
    implementation("org.opencv:opencv:4.14.0")
}
