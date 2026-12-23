// SPDX-License-Identifier: GPL-2.0-or-later
package com.bachatas4.android

import android.content.Context
import android.net.Uri
import android.os.storage.StorageManager
import android.provider.DocumentsContract
import java.io.IOException
import space.co.ppss44.GameFolder

/** Remember only local folders selected through Android. A web action can supply an ID, never a path. */
internal object LinkedGames {
    private const val STORE = "ppss44-linked-games-v1"
    private val title = Regex("[A-Z]{4}[0-9]{5}")
    private fun prefs(context: Context) = context.getSharedPreferences(STORE, Context.MODE_PRIVATE)

    fun document(uri: Uri): String {
        if (uri.scheme != "content" || uri.authority != "com.android.externalstorage.documents" ||
            !DocumentsContract.isTreeUri(uri)) {
            throw IOException("Choose a local folder in phone storage or on an SD card.")
        }
        return DocumentsContract.getTreeDocumentId(uri).also { GameFolder.volume(it) }
    }

    fun inspect(context: Context, doc: String, expected: String? = null): GameFolder {
        val name = GameFolder.volume(doc)
        val storage = context.getSystemService(Context.STORAGE_SERVICE) as StorageManager
        val root = storage.storageVolumes.firstOrNull {
            if (name.equals("primary", true)) it.isPrimary else name.equals(it.uuid, true)
        }?.directory ?: throw IOException("Reconnect the phone storage or SD card containing this game.")
        return GameFolder.open(root, doc, expected)
    }

    fun ids(context: Context) = prefs(context).all.keys.filter { title.matches(it) }.sorted()
    fun contains(context: Context, id: String) = title.matches(id) && prefs(context).contains(id)

    fun open(context: Context, id: String): GameFolder {
        require(title.matches(id))
        val doc = prefs(context).getString(id, null) ?: throw IOException("Link this folder again.")
        return inspect(context, doc, id)
    }

    fun link(context: Context, doc: String, expected: String?, progress: space.co.ppss44.GameScan.Progress): Pair<String, String> {
        val folder = inspect(context, doc, expected)
        val scan = space.co.ppss44.GameScan.check(folder, progress)
        val id = inspect(context, doc, folder.info.id).info.id
        if (!prefs(context).edit().putString(id, doc).putString("scan-$id", scan.summary()).commit()) throw IOException("Could not remember this folder.")
        return id to scan.summary()
    }

    fun scanSummary(context: Context, id: String) = prefs(context).getString("scan-$id", null)

    fun unlink(context: Context, id: String) {
        require(title.matches(id))
        if (!prefs(context).edit().remove(id).remove("scan-$id").commit()) throw IOException("Could not remove the link.")
    }
}
