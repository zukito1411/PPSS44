// SPDX-License-Identifier: GPL-2.0-or-later
package space.co.ppss44;

import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.Locale;

/** Inspect the complete selected tree without staging game data or following links. */
public final class GameScan extends SimpleFileVisitor<Path> {
    public interface Progress { void checked(int files, String section); }
    private final Path root;
    private final Progress progress;
    private long lastUpdate;
    private String lastSection = "";
    private boolean executable, metadata;
    public int files, folders;
    public long bytes;

    private GameScan(Path root, Progress progress) {
        this.root = root;
        this.progress = progress;
    }

    public static GameScan check(GameFolder folder, Progress progress) throws IOException {
        Path path = folder.root.toPath();
        if (!path.equals(path.toRealPath())) throw new IOException("The selected folder moved. Choose it again.");
        GameScan result = new GameScan(path, progress);
        Files.walkFileTree(path, result);
        if (!result.executable || !result.metadata) {
            throw new IOException("The game files changed. Choose the game folder again.");
        }
        return result;
    }

    private IOException problem(Path file) {
        String name = root.relativize(file).toString();
        if (name.length() > 92) name = "…" + name.substring(name.length()-90);
        return new IOException("Can’t read " + (name.isEmpty() ? "the game folder" : name)
                + ". Check that the folder is still accessible and fully extracted.");
    }

    @Override public FileVisitResult preVisitDirectory(Path dir, BasicFileAttributes attrs) throws IOException {
        if (attrs.isSymbolicLink() || !dir.equals(dir.toRealPath())) throw problem(dir);
        if (!dir.equals(root)) folders++;
        if (progress != null && dir.equals(root)) progress.checked(files, "");
        return FileVisitResult.CONTINUE;
    }

    private String section(Path path) {
        Path part = root.relativize(path);
        return part.getNameCount() <= 1 ? "" : part.getName(0).toString();
    }

    @Override public FileVisitResult visitFile(Path file, BasicFileAttributes attrs) throws IOException {
        if (!attrs.isRegularFile() || attrs.isSymbolicLink()) throw problem(file);
        String relative = root.relativize(file).toString();
        String section = section(file);
        long now = System.nanoTime();
        if (progress != null && (!section.equals(lastSection) || now - lastUpdate > 150_000_000L)) {
            progress.checked(files, section);
            lastSection = section;
            lastUpdate = now;
        }
        // Test the same random-access reads the loader needs, including large archive offsets.
        // Empty placeholder files can be valid. Executables and required metadata must have data.
        try (RandomAccessFile in = new RandomAccessFile(file.toFile(), "r")) {
            long size = in.length();
            if (size != attrs.size()) throw problem(file);
            if (size > 0) {
                if (in.read() < 0) throw problem(file);
                in.seek(size - 1);
                if (in.read() < 0) throw problem(file);
            }
            if (relative.equalsIgnoreCase("eboot.bin")) executable = size > 0;
            if (relative.equalsIgnoreCase("sce_sys/param.sfo")) metadata = size > 0;
            bytes += size;
        } catch (IOException | SecurityException ex) {
            throw problem(file);
        }
        files++;
        return FileVisitResult.CONTINUE;
    }

    @Override public FileVisitResult visitFileFailed(Path file, IOException error) throws IOException {
        throw problem(file);
    }
    @Override public FileVisitResult postVisitDirectory(Path dir, IOException error) throws IOException {
        if (error != null) throw problem(dir);
        return FileVisitResult.CONTINUE;
    }

    public String summary() {
        return String.format(Locale.US, "%,d files · %,d folders · %,.1f MB", files, folders, bytes / 1_000_000.0);
    }
}
