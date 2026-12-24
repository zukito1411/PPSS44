// SPDX-License-Identifier: GPL-2.0-or-later
// Run against a local user-provided ZIP. The ZIP is never bundled or executed by this test.
import com.bachatas4.android.runtime.driver.*
import com.bachatas4.android.runtime.vortek.AndroidTurnip
import space.co.ppss44.BootPlan
import java.io.File
import java.nio.file.Files

fun main(args: Array<String>) {
    val dir = Files.createTempDirectory("ppss44-driver")
    try {
        val installer = TurnipPackageInstaller(dir, 36)
        val registry = DriverRegistry(dir)
        val file = File(args.first())
        val source = DriverPackageSource(assetName = file.name)
        val driver = installer.install(file.inputStream(), source)
        check(driver.metadata.abi == DriverAbi.ANDROID_BIONIC)
        check(driver.icdManifest == null && driver.library.toFile().isFile)
        check(registry.resolve(driver.metadata.id) == driver)
        check(installer.install(file.inputStream(), source) == driver)
        check(BootPlan.driver(driver.metadata.id, false) == "system-vortek")
        check(BootPlan.host("auto", driver.metadata.id, false, 37, 4096) == "native")
        val argv = BootPlan.androidArguments("/storage/emulated/0/PS4/CUSA15000", "/files/data",
            1280, 720, driver.root.toString(), driver.library.fileName.toString())
        check(argv[7] == driver.root.toString() && argv[8] == "libvulkan_freedreno.so" && argv[9] == "adrenotools")
        println("PASS native Bionic V41 launch arguments with no bridge")
        AndroidTurnip("/data/app/example/lib/arm64", driver)
        println("PASS Android import, reload and transport selection: ${driver.metadata.displayName} ${driver.metadata.id}")
        if (args.size > 1) {
            val linux = File(args[1]).listFiles()!!.filter { it.extension == "zip" }
            check(linux.size == 6)
            linux.forEach {
                val direct = installer.install(it.inputStream(), DriverPackageSource(assetName = it.name))
                check(direct.metadata.abi == DriverAbi.LINUX_GLIBC && direct.icdManifest != null)
                check(BootPlan.driver(direct.metadata.id, true) == direct.metadata.id)
                check(runCatching { AndroidTurnip("/data/app/example/lib/arm64", direct) }.isFailure)
            }
            val recovery = requireNotNull(registry.resolve(BootPlan.GEN8_ID))
            check(recovery.metadata.sha256 == BootPlan.GEN8_SHA)
            check(recovery.metadata.assetName == BootPlan.GEN8_NAME)
            check(BootPlan.retryDirect(true, 133, 0, false, false, false))
            check(BootPlan.driver(recovery.metadata.id, true) != "system-vortek")
            check(registry.resolve(driver.metadata.id) == driver)
            println("PASS V41 startup recovery uses bundled Gen8 v5 and preserves V41")
            println("PASS all six Linux driver packages kept on direct path")
        }
    } finally {
        dir.toFile().deleteRecursively()
    }
}
