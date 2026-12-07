import java.nio.file.Files

// homr's three models, which read a photographed page, and RapidOCR's three, which read its
// words, as an install-time asset pack: Google Play installs it with the app (it allows 1 GB of
// these) and the base APK stays small. The app reads them as its own assets, under homr/. An APK
// built with assembleDebug has no asset packs, so it has no Scan button; build the bundle and
// install it with bundletool's --local-testing (docs/android.md). The app's bundle tasks run
// placeModels (app/build.gradle.kts).
plugins {
    id("com.android.asset-pack")
}

assetPack {
    packName.set("models")
    dynamicDelivery {
        deliveryType.set("install-time")
    }
}

// The plugin reads only src/main/assets, so the models are put there (ignored by git) from
// engines/homr, where tools/fetch_engines.py unpacks them for the desktop's packages too, with
// their licences and the note of where their sources are: as hard links where the disk allows,
// so they take no room twice, otherwise as copies.
val engines = rootDir.resolve("../engines/homr")
val packed = projectDir.resolve("src/main/assets/homr")
val homrModels = listOf("segnet_", "encoder_", "decoder_")
val wordModels = Regex("""WORD_MODELS = \(([^)]*)\)""")
    .find(rootDir.resolve("../euterpes/omr_worker.py").readText())!!.groupValues[1]
    .let { names -> Regex(""""([^"]+)"""").findAll(names).map { it.groupValues[1] }.toList() }
val notes = listOf("LICENSE.txt", "OCR-LICENSE.txt", "SOURCE.txt")

val placeModels by tasks.registering {
    description = "Puts homr's and RapidOCR's models from engines/homr into the asset pack."
    inputs.files(
        fileTree(engines) {
            include(homrModels.map { "$it*.onnx" } + wordModels + notes)
        },
    )
    outputs.dir(packed)
    doLast {
        val missing = "The models are not all in engines/homr: run python tools/fetch_engines.py"
        val homr = homrModels.map { prefix ->
            engines.listFiles { file -> file.name.startsWith(prefix) && file.name.endsWith(".onnx") }
                ?.singleOrNull()
                ?: throw GradleException(missing)
        }
        val rest = (wordModels + notes).map { name ->
            engines.resolve(name).takeIf { it.isFile } ?: throw GradleException(missing)
        }
        packed.deleteRecursively()
        packed.mkdirs()
        for (file in homr + rest) {
            val place = packed.resolve(file.name).toPath()
            try {
                Files.createLink(place, file.toPath())
            } catch (_: Exception) {
                Files.copy(file.toPath(), place)
            }
        }
    }
}
