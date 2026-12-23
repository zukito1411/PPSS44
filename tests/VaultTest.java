import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.util.zip.*;
import space.co.ppss44.SaveVault;
public class VaultTest {
 static void require(boolean b){ if(!b)throw new AssertionError(); }
 static File add(SaveVault vault,Path path)throws Exception{
   try(InputStream input=Files.newInputStream(path)){return vault.add(input);}
 }
 static void reject(SaveVault vault,byte[] data)throws Exception{
   int before=vault.list().length;
   try { vault.add(new ByteArrayInputStream(data));throw new AssertionError("Invalid file accepted"); }
   catch(IOException expected){System.out.println("Rejected: "+expected.getMessage());}
   require(vault.list().length==before);
 }
 public static void main(String[] args)throws Exception{
   Path base=Files.createTempDirectory("ppss44-").toRealPath();
   String id="CUSA15000";
   Path original=Paths.get(args[0]),adapted=Paths.get(args[1]),donor=Paths.get(args[2]);
   SaveVault vault=new SaveVault(base.toFile(),id);
   File source=add(vault,original);Thread.sleep(10);
   File converted=add(vault,adapted);
   require(converted.getName().endsWith("-id.zip"));
   ByteArrayOutputStream buf=new ByteArrayOutputStream();
   vault.write(converted.getName(),buf);
   require(Arrays.equals(buf.toByteArray(),Files.readAllBytes(adapted)));
   reject(vault,Files.readAllBytes(donor));
   reject(new SaveVault(base.toFile(),"CUSA18758"),Files.readAllBytes(adapted));
   reject(vault,new byte[]{2,5,32});
   buf.reset();
   try(ZipOutputStream bad=new ZipOutputStream(buf)){
     bad.putNextEntry(new ZipEntry("../outside"));bad.write(new byte[]{5});bad.closeEntry();
   }
   reject(vault,buf.toByteArray());
   buf.reset();
   try(ZipFile good=new ZipFile(adapted.toFile());ZipOutputStream bad=new ZipOutputStream(buf)){
     for(ZipEntry ent:Collections.list(good.entries())){
       bad.putNextEntry(new ZipEntry(ent.getName()));
       byte[] bytes=good.getInputStream(ent).readAllBytes();
       if(ent.getName().equals("saves/sce_sdmemory/memory.dat"))bytes[99]^=1;
       bad.write(bytes);bad.closeEntry();
     }
   }
   reject(vault,buf.toByteArray());
   Path live=base.resolve("1000/savedata/"+id);
   try(ZipFile z=new ZipFile(original.toFile())){
     for(ZipEntry ent:Collections.list(z.entries()))if(ent.getName().startsWith("saves/")){
       Path out=live.resolve(ent.getName().substring(6));
       require(out.normalize().startsWith(live));
       Files.createDirectories(out.getParent());
       Files.copy(z.getInputStream(ent),out);
     }
   }
   Path memory=live.resolve("sce_sdmemory/memory.dat");
   byte[] before=Files.readAllBytes(memory);
   vault.restore(converted.getName(),live.toFile());
   require(vault.list().length==3);
   byte[] imported=Files.readAllBytes(memory);
   require(!Arrays.equals(imported,before));
   try(ZipFile z=new ZipFile(donor.toFile())){
     require(Arrays.equals(imported,z.getInputStream(z.getEntry("10000001_CUSA18758_sce_sdmemory/memory.dat")).readAllBytes()));
   }
   require(Arrays.equals(imported,Files.readAllBytes(live.resolve("sce_sdmemory/sce_backup/memory.dat"))));
   String auto=vault.list()[0].getName();
   Thread.sleep(10);
   vault.restore(auto,live.toFile());
   require(Arrays.equals(before,Files.readAllBytes(memory)));
   Path recovery=live.resolveSibling(".prev-"+id);
   Files.move(live,recovery);
   SaveVault.recover(live.getParent().toFile(),id);
   require(Arrays.equals(before,Files.readAllBytes(memory)));
   vault.remove(source.getName());require(vault.list().length==3);
   System.out.println("PASS: both Bachata manifests, export round-trip, test restore and automatic backup rollback.");
   try(var stream=Files.walk(base)){for(Path p:stream.sorted(Comparator.reverseOrder()).toList())Files.delete(p);}
 }
}
