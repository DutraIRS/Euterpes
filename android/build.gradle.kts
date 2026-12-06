plugins {
    id("com.android.application") version "8.10.1" apply false
    id("com.android.asset-pack") version "8.10.1" apply false
    id("org.jetbrains.kotlin.android") version "2.1.0" apply false
    id("org.jetbrains.kotlin.plugin.compose") version "2.1.0" apply false
    id("com.chaquo.python") version "17.2.0" apply false
}

// Where android/local.properties names a build root (euterpes.buildRoot=D:/somewhere), each
// module builds there, in a folder of its name: a disk with room, not the repository's. The
// fetched wheels stay in android/build, where fetch_wheels.py puts them.
val buildRoot = java.util.Properties().apply {
    rootDir.resolve("local.properties").takeIf { it.isFile }?.inputStream()?.use(::load)
}.getProperty("euterpes.buildRoot")
if (buildRoot != null) {
    subprojects { layout.buildDirectory.set(file("$buildRoot/${project.name}")) }
}

tasks.register<Delete>("clean") {
    delete(rootProject.layout.buildDirectory)
}
