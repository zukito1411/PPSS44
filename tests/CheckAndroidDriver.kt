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
            println("PASS all six Linux driver packages kept on direct path")
        }
    } finally {
        dir.toFile().deleteRecursively()
    }
}
