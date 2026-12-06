import java.nio.file.Files

// homr's three models, which read a photographed page, as an install-time asset pack: Google
// Play installs it with the app (it allows 1 GB of these) and the base APK stays small. The app
// reads them as its own assets, under homr/. An APK built with assembleDebug has no asset packs,
// so it has no Scan button; build the bundle and install it with bundletool's --local-testing
// (docs/android.md). The app's bundle tasks run placeModels (app/build.gradle.kts).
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
// engines/homr, where tools/fetch_engines.py unpacks them for the desktop's packages too: as hard
// links where the disk allows, so they take no room twice, otherwise as copies.
val engines = rootDir.resolve("../engines/homr")
val packed = projectDir.resolve("src/main/assets/homr")
val homrVersion = Regex("""HOMR = "([^"]+)"""")
    .find(rootDir.resolve("../tools/fetch_engines.py").readText())!!.groupValues[1]

val placeModels by tasks.registering {
    description = "Puts homr's models from engines/homr into the asset pack."
    inputs.files(fileTree(engines) { include("segnet_*.onnx", "encoder_*.onnx", "decoder_*.onnx", "LICENSE.txt") })
    inputs.property("homr", homrVersion)
    outputs.dir(packed)
    doLast {
        val wanted = listOf("segnet_", "encoder_", "decoder_").map { prefix ->
            engines.listFiles { file -> file.name.startsWith(prefix) && file.name.endsWith(".onnx") }
                ?.singleOrNull()
                ?: throw GradleException("homr's models are not in engines/homr: run python tools/fetch_engines.py")
        }
        packed.deleteRecursively()
        packed.mkdirs()
        for (file in wanted + engines.resolve("LICENSE.txt")) {
            val place = packed.resolve(file.name).toPath()
            try {
                Files.createLink(place, file.toPath())
            } catch (_: Exception) {
                Files.copy(file.toPath(), place)
            }
        }
        packed.resolve("SOURCE.txt").writeText(
            """
            |The models of homr $homrVersion, unmodified, as its authors release them.
            |homr is free software under the GNU Affero General Public License, version 3 (LICENSE.txt).
            |
            |Its source code: https://github.com/liebharc/homr/tree/v$homrVersion
            |The models: https://github.com/liebharc/homr/releases/tag/onnx_checkpoints
            |""".trimMargin(),
        )
    }
}
