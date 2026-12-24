// SPDX-License-Identifier: GPL-2.0-only
package com.bachatas4.android

import android.view.ViewGroup
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.unit.dp
import com.bachatas4.android.feature.session.TouchLayoutDependencies
import com.bachatas4.android.feature.session.controller.FixedControllerOverlay
import com.bachatas4.android.runtime.input.Ps4Button
import dagger.hilt.android.EntryPointAccessors.fromApplication
import it.gssoft.lumenemu.spike.RuntimeActivity
import kotlin.math.roundToInt

class NativePlayerActivity : RuntimeActivity() {
    private val active = mutableStateOf(false)
    private val physical = mutableStateOf(false)

    override fun updatePad(ready: Boolean, attached: Boolean) {
        active.value = ready
        physical.value = attached
    }

    override fun installPad() {
        val dependencies = fromApplication(applicationContext, TouchLayoutDependencies::class.java)
        val pad = dependencies.touchLayoutRepository().load(intent.getStringExtra("layout"))
        val layer = ComposeView(this)
        layer.setContent {
            Box(Modifier.fillMaxSize().systemBarsPadding().displayCutoutPadding()) {
                if (active.value && !physical.value) {
                    FixedControllerOverlay(layout = pad, onSnapshot = { state ->
                        fun stick(value: Float) = ((value + 1f) * 127.5f).roundToInt().coerceIn(0, 255)
                        fun trigger(value: Float, bit: Long) =
                            if ((state.buttons and bit) != 0L) 255 else (value * 255).roundToInt().coerceIn(0, 255)
                        input(state.buttons, intArrayOf(stick(state.leftX), stick(state.leftY),
                            stick(state.rightX), stick(state.rightY), trigger(state.leftTrigger, Ps4Button.L2),
                            trigger(state.rightTrigger, Ps4Button.R2)))
                    })
                } else if (!active.value) {
                    Surface(Modifier.align(Alignment.Center), color = Color(0xe6082255),
                        contentColor = Color.White, shape = MaterialTheme.shapes.large) {
                        Text("Native Bionic  ·  " + intent.getStringExtra("driver").orEmpty(),
                            modifier = Modifier.padding(horizontal = 24.dp, vertical = 14.dp))
                    }
                }
            }
        }
        mLayout.addView(layer, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
    }
}
