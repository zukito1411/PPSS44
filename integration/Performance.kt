// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android.runtime.settings

import kotlin.math.roundToInt
import kotlinx.serialization.Serializable

@Serializable enum class FexPreset { DEFAULT, SAFE, PERFORMANCE, CUSTOM }
@Serializable enum class FrameGenerationMode { OFF, ZEROFG_2X, ZEROFG_3X, ZEROFG_4X }

/** Only these options can cross the profile -> native environment boundary. */
data class Performance(
    val preset: FexPreset,
    val custom: Map<String, String>,
    val frames: FrameGenerationMode,
    val mali: Boolean?,
) {
    companion object {
        val defaults = linkedMapOf(
            "TSOEnabled" to "1", "VectorTSOEnabled" to "0", "HalfBarrierTSOEnabled" to "1",
            "StrictInProcessSplitLocks" to "0", "SMCChecks" to "mtrack", "Multiblock" to "1",
            "MaxInst" to "5000", "DynamicL1Cache" to "1",
        )

        fun resolve(global: RuntimeProfile, game: RuntimeProfile?): Performance {
            val cpu = if (game?.fexPreset != null) game else global
            return Performance(cpu.fexPreset ?: FexPreset.DEFAULT, cpu.customFex,
                game?.frameGenerationMode ?: global.frameGenerationMode ?: FrameGenerationMode.OFF,
                game?.maliGpuOptimizations ?: global.maliGpuOptimizations)
        }

        fun validate(values: Map<String, String>) {
            values.forEach { (key, value) ->
                require(key in defaults && when (key) {
                    "MaxInst" -> value.toIntOrNull()?.let { it in 1..10000 } == true
                    "SMCChecks" -> value in setOf("mtrack", "none")
                    else -> value in setOf("0", "1")
                }) { "Invalid FEX option: $key" }
            }
        }
    }

    fun environment(refreshHz: Float): Map<String, String> = buildMap {
        val overrides = when (preset) {
            FexPreset.DEFAULT -> emptyMap()
            FexPreset.SAFE -> mapOf("VectorTSOEnabled" to "1", "StrictInProcessSplitLocks" to "1",
                "Multiblock" to "0", "MaxInst" to "1000", "DynamicL1Cache" to "0")
            FexPreset.PERFORMANCE -> mapOf("SMCChecks" to "none", "MaxInst" to "10000")
            FexPreset.CUSTOM -> custom.also { validate(it) }
        }
        (defaults + overrides).forEach { (name, value) -> put("FEX_" + name.uppercase(), value) }
        val hz = refreshHz.takeIf { it in 24f..240f } ?: 60f
        put("BACHATA_DISPLAY_REFRESH_MILLIHZ", (hz * 1000).roundToInt().toString())
        if (frames == FrameGenerationMode.OFF) {
            put("BACHATA_LSFG_MODE", "off")
        } else {
            put("BACHATA_FG_ENGINE", "zerofg")
            put("BACHATA_LSFG_MODE", frames.name.substringAfter('_').lowercase())
        }
        mali?.let { put("BACHATA_MALI_GPU_OPT", if (it) "1" else "0") }
    }
}
