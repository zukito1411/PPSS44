// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android.runtime.settings

import com.bachatas4.android.runtime.config.ShadPs4ConfigManager
import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.DriverPackageSource
import com.bachatas4.android.runtime.driver.TurnipPackageInstaller
import java.nio.file.Files
import kotlinx.serialization.json.*
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class ReleaseProfileTest {
    @get:Rule val temp = TemporaryFolder()
    private val catalog = RuntimeSettingCatalog.loadFromResources()
    private val resolver = RuntimeProfileResolver(catalog.shadPs4)

    @Test fun androidTurnipRequiresVulkanModuleAndSkipsLinuxManifest() {
        val installer = TurnipPackageInstaller(temp.newFolder().toPath(), 31)
        fun install(module: Boolean): com.bachatas4.android.runtime.driver.InstalledDriver {
            val stream = java.io.ByteArrayOutputStream()
            java.util.zip.ZipOutputStream(stream).use { zip ->
                zip.putNextEntry(java.util.zip.ZipEntry("meta.json"))
                zip.write("""{"schemaVersion":1,"name":"Test","libraryName":"libvulkan_test.so"}""".toByteArray())
                zip.closeEntry()
                zip.putNextEntry(java.util.zip.ZipEntry("libvulkan_test.so"))
                val header = ByteArray(64)
                byteArrayOf(127, 69, 76, 70, 2, 1).copyInto(header)
                header[18] = 183.toByte()
                zip.write(header)
                zip.write("libc.so\u0000".toByteArray())
                if (module) zip.write("HMI\u0000".toByteArray())
                zip.closeEntry()
            }
            return installer.install(stream.toByteArray().inputStream(), DriverPackageSource(assetName = "driver.zip"))
        }
        val installed = install(true)
        assertEquals(DriverAbi.ANDROID_BIONIC, installed.metadata.abi)
        assertNull(installed.icdManifest)
        assertTrue(runCatching { install(false) }.exceptionOrNull() is IllegalArgumentException)
    }

    @Test fun releaseScopesAndDriverInheritance() {
        assertEquals(95, catalog.shadPs4.size)
        val global = RuntimeProfile(driverId = "turnip-77f4435ceb1944c3", values = mapOf(
            "gpu.fs_relaxed_precision" to JsonPrimitive(true),
            "general.font_dir" to JsonPrimitive("original")))
        val game = RuntimeProfile(driverId = "system", values = mapOf("general.font_dir" to JsonPrimitive("ignored")))
        val resolved = resolver.resolve(global, game)
        assertEquals("system", resolved.driverId)
        assertEquals(global.driverId, resolver.resolve(global, game.copy(driverId = null)).driverId)
        assertEquals(JsonPrimitive("original"), resolved.settings.getValue("general.font_dir").value)
        assertFalse(resolved.boolean("gpu.fs_relaxed_precision"))
        assertTrue(resolver.resolve(global, game.copy(values = global.values)).boolean("gpu.fs_relaxed_precision"))
    }

    @Test fun launchTuning() {
        val global = RuntimeProfile(fexPreset = FexPreset.PERFORMANCE, frameGenerationMode = FrameGenerationMode.ZEROFG_4X)
        val perf = resolver.resolve(global, RuntimeProfile()).performance.environment(119.88f)
        assertEquals("10000", perf["FEX_MAXINST"])
        assertEquals("none", perf["FEX_SMCCHECKS"])
        assertEquals("zerofg", perf["BACHATA_FG_ENGINE"])
        assertEquals("4x", perf["BACHATA_LSFG_MODE"])
        assertEquals("119880", perf["BACHATA_DISPLAY_REFRESH_MILLIHZ"])
        val safe = RuntimeProfile(fexPreset = FexPreset.SAFE, frameGenerationMode = FrameGenerationMode.OFF)
        val env = resolver.resolve(global, safe).performance.environment(Float.NaN)
        assertEquals("1000", env["FEX_MAXINST"])
        assertEquals("1", env["FEX_VECTORTSOENABLED"])
        assertFalse(env.containsKey("BACHATA_FG_ENGINE"))
        assertEquals("off", env["BACHATA_LSFG_MODE"])
        val custom = safe.copy(fexPreset = FexPreset.CUSTOM, customFex = mapOf("MaxInst" to "1700"))
        assertEquals("1700", resolver.resolve(global, custom).performance.environment(60f)["FEX_MAXINST"])
        assertThrows(IllegalArgumentException::class.java) {
            resolver.resolve(global, custom.copy(customFex = mapOf("PATH" to "unexpected")))
        }
    }

    @Test fun switchingTitlesRemovesPriorNativeOverrides() {
        val home = temp.newFolder().toPath()
        val file = home.resolve(".local/share/shadPS4/config.json")
        Files.createDirectories(file.parent)
        Files.writeString(file, """{"Audio":{"future":7}}""")
        val game = RuntimeProfile(values = mapOf("audio.audio_backend" to JsonPrimitive("OpenAL"),
            "gpu.display_mode" to JsonPrimitive("Crop"), "gpu.fs_relaxed_precision" to JsonPrimitive(true)))
        ShadPs4ConfigManager.write(home, resolver.resolve(RuntimeProfile(), game))
        fun config(section: String) = Json.parseToJsonElement(Files.readString(file)).jsonObject.getValue(section).jsonObject
        assertEquals(JsonPrimitive(1), config("Audio")["audio_backend"])
        assertEquals(JsonPrimitive(true), config("GPU")["fs_relaxed_precision"])
        ShadPs4ConfigManager.write(home, resolver.resolve(RuntimeProfile(), RuntimeProfile()))
        assertFalse(config("Audio").containsKey("audio_backend"))
        assertEquals(JsonPrimitive(7), config("Audio")["future"])
        assertEquals(JsonPrimitive(false), config("GPU")["fs_relaxed_precision"])
    }

    @Test fun installPinnedPackages() {
        val assets = System.getProperty("ppss44.drivers") ?: System.getenv("PPSS44_DRIVERS")
        require(!assets.isNullOrBlank())
        val dir = java.io.File(assets)
        val installer = TurnipPackageInstaller(temp.newFolder().toPath(), 31)
        val index = Json.parseToJsonElement(dir.resolve("catalog.json").readText()).jsonArray
        assertEquals(6, index.size)
        for (spec in index) {
            fun field(name: String) = spec.jsonObject.getValue(name).jsonPrimitive.content
            val file = dir.resolve(field("name"))
            val driver = installer.install(file.inputStream(), DriverPackageSource(assetName = file.name))
            assertEquals(field("sha256"), driver.metadata.sha256)
            val linux = field("host") == "GLIBC"
            assertTrue(linux)
            assertEquals(linux, driver.metadata.abi == DriverAbi.LINUX_GLIBC)
            assertEquals(linux, driver.icdManifest != null)
            assertEquals(field("gpu") == "Mali", driver.metadata.id.startsWith("panvk-"))
        }
    }
}
