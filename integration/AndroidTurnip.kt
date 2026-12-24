// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android.runtime.vortek

import com.bachatas4.android.runtime.driver.DriverAbi
import com.bachatas4.android.runtime.driver.InstalledDriver
import java.nio.file.Files
import java.nio.file.LinkOption

/** The Android side of Vortek loads the driver. The Linux process only sees Vortek's ICD. */
class AndroidTurnip(private val nativeDir: String, private val driver: InstalledDriver) :
    VortekNativeBridgeApi by DefaultVortekNativeBridge {
    init {
        require(driver.metadata.abi == DriverAbi.ANDROID_BIONIC && driver.icdManifest == null)
        require(driver.root.fileName.toString() == driver.metadata.id)
        require(driver.library.parent == driver.root && !Files.isSymbolicLink(driver.root))
        require(Files.isRegularFile(driver.library, LinkOption.NOFOLLOW_LINKS))
        require(driver.metadata.libraryRelativePath.matches(Regex("(?:lib)?vulkan[._-][A-Za-z0-9._-]+[.]so")))
        require(nativeDir.startsWith("/") && driver.root.isAbsolute)
    }

    override fun nativeStartServer(socketPath: String, expectedClientBuild: String, serverBuild: String) =
        VortekNativeBridge.nativeStartServer(socketPath, expectedClientBuild, serverBuild,
            nativeDir, driver.root.toString() + "/", driver.metadata.libraryRelativePath)
}
