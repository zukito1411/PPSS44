// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.nio.file.Files;

/** Resolves one game on an Android storage volume. Never creates files or visits game archives. */
public final class GameFolder {
    public final File root;
    public final TitleInfo info;
    private GameFolder(File root, TitleInfo info) {
        this.root = root;
        this.info = info;
    }

    public static String volume(String documentId) throws IOException {
        int split = documentId.indexOf(':');
        if (split < 1 || split != documentId.lastIndexOf(':') ||
                !documentId.substring(0,split).matches("(?i)primary|[0-9a-f-]{4,64}")) {
            throw new IOException("Select a folder in phone storage or on an SD card.");
        }
        return documentId.substring(0,split);
    }

    private static void regular(File f, String name) throws IOException {
        if (!f.getCanonicalFile().equals(f) || Files.isSymbolicLink(f.toPath()) ||
                !f.isFile() || !f.canRead() || f.length() == 0) {
            throw new IOException("Choose the folder containing eboot.bin and sce_sys. Cannot read " + name + ".");
        }
    }

    public static GameFolder open(File volumeRoot, String documentId, String expectedId) throws IOException {
        String relative = documentId.substring(volume(documentId).length()+1);
        String[] parts = relative.split("/",-1);
        if (parts[0].equalsIgnoreCase("Android") || parts.length > 64) {
            throw new IOException("Choose an extracted game outside the Android folder.");
        }
        File base = volumeRoot.getCanonicalFile();
        File dir = base;
        for (String part : parts) {
            if (part.isEmpty() || part.equals(".") || part.equals("..") ||
                    part.indexOf('\\') >= 0 || part.indexOf('\0') >= 0) {
                throw new IOException("Choose a specific game folder.");
            }
            dir = new File(dir,part);
            if (Files.isSymbolicLink(dir.toPath())) throw new IOException("Choose the original game folder.");
        }
        if (!dir.getCanonicalFile().equals(dir) || !dir.toPath().startsWith(base.toPath()) ||
                !dir.isDirectory() || !dir.canRead()) {
            throw new IOException("Game folder unavailable. Reconnect storage or choose it again.");
        }
        File boot = new File(dir,"eboot.bin");
        File meta = new File(dir,"sce_sys/param.sfo");
        regular(boot,"eboot.bin");
        regular(meta,"sce_sys/param.sfo");
        // Check actual read access even on volumes where stat succeeds but open fails.
        try (FileInputStream input = new FileInputStream(boot)) {
            if (input.read() < 0) throw new IOException("The game executable is empty.");
        }
        long size = meta.length();
        if (size < 20 || size > 1048576) throw new IOException("Invalid game metadata.");
        byte[] bytes = new byte[(int)size];
        try (DataInputStream input = new DataInputStream(new FileInputStream(meta))) {
            input.readFully(bytes);
        }
        TitleInfo info = TitleInfo.parse(bytes);
        if (expectedId != null && !info.id.equals(expectedId)) {
            throw new IOException("This folder now contains a different game. Choose the original folder.");
        }
        return new GameFolder(dir, info);
    }
}
