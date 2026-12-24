import space.co.ppss44.GameFolder;
import space.co.ppss44.GameScan;
import java.io.IOException;
import java.nio.file.*;

public class GameFolderTest {
    private static final String DOC = "primary:PS4/CUSA15000";
    private static void reject(Path volume, String doc, String id) throws Exception {
        try {
            GameFolder.open(volume.toFile(), doc, id);
            throw new AssertionError("Unexpected link " + doc);
        } catch (IOException expected) { }
    }

    public static void main(String[] args) throws Exception {
        Path root = Files.createDirectories(Paths.get(args[0])).toRealPath();
        Path game = root.resolve("PS4/CUSA15000");
        Path metadata = Files.createDirectories(game.resolve("sce_sys")).resolve("param.sfo");
        Path boot = game.resolve("eboot.bin");
        reject(root, DOC, null);
        Files.write(metadata, SfoTest.fixture().put(72,"CUSA15000".getBytes()).array());
        Files.createFile(boot);
        reject(root, DOC, null);
        Files.write(boot, new byte[]{1,2,3});
        Files.createDirectories(game.resolve("archives"));
        Files.write(game.resolve("archives/untouched"), new byte[]{42});
        // Match the user's folder layout with synthetic files only.
        for (int i=1;i<256;i++) Files.write(game.resolve("archives/part "+i), new byte[]{1,2,3});
        for (String name : new String[]{"raw/scripts/missions", "sce_module", "sce_sys/extra"}) {
            Path dir=Files.createDirectories(game.resolve(name));
            int n=name.startsWith("raw")?16:name.startsWith("sce_module")?3:24;
            for(int i=0;i<n;i++) Files.write(dir.resolve("part_"+i), new byte[]{1,2});
        }
        GameFolder linked=GameFolder.open(root.toFile(),DOC,"CUSA15000");
        GameScan first=GameScan.check(linked,null);
        if(first.files!=301 || first.folders!=7 || first.bytes!=3+128+1+255*3+43*2)
            throw new AssertionError(first.summary());
        Path extra=Files.createFile(game.resolve("raw/scripts/missions/new"));
        if(GameScan.check(linked,null).files!=302) throw new AssertionError("Missed nested new file");
        Files.delete(extra);
        Path outside=Files.createSymbolicLink(game.resolve("archives/external"),root);
        try {
            GameScan.check(linked,null);
            throw new AssertionError("Followed a link outside the game");
        } catch(IOException expected) {
            if(!expected.getMessage().contains("archives/external")) throw expected;
        }
        Files.delete(outside);
        System.out.println("PASS: recursive one-time link scan of "+first.summary()+", new files and inaccessible paths");
        long count;
        try (var files = Files.walk(root)) { count = files.count(); }
        for (String volume : new String[]{"primary","1234-ABCD"}) {
            GameFolder selected = GameFolder.open(root.toFile(),volume+":PS4/CUSA15000","CUSA15000");
            if (!selected.info.id.equals("CUSA15000") || !Files.isSameFile(selected.root.toPath(),game))
                throw new AssertionError("Expected original game");
        }
        try (var files = Files.walk(root)) {
            if (files.count() != count || Files.readAllBytes(game.resolve("archives/untouched"))[0] != 42)
                throw new AssertionError("Game modified");
        }
        reject(root, DOC, "CUSA18758");
        for (String path : new String[]{"primary:PS4","primary:","primary:/PS4/CUSA15000",
            "primary:PS4/../PS4/CUSA15000","primary:Android/data","primary:PS4//CUSA15000",
            "primary:PS4/./CUSA15000","cloud:PS4/CUSA15000","primary:PS4/CUSA15000:foo"})
            reject(root,path,null);
        Files.createSymbolicLink(root.resolve("alias"),game);
        reject(root,"primary:alias",null);
        Files.delete(boot);
        Files.createSymbolicLink(boot,metadata);
        reject(root,DOC,null);
        System.out.println("PASS: direct game folder, original files, identity, invalid paths and links");
    }
}
