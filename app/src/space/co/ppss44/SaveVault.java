package space.co.ppss44;
import java.io.*;
import java.util.*;
import java.util.regex.*;
import java.util.zip.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/** Private per-title storage. The companion treats archives as opaque after inspection. */
public final class SaveVault {
    private static final int MIB=1024*1024, MAX_FILES=4096;
    private static final long RAW=512L*MIB, ZIP=256L*MIB;
    private static final Pattern TITLE=Pattern.compile("(?i)CUSA[0-9]{5}");
    private final String id;
    private final File dir;
    private static void check(boolean ok,String message)throws IOException{
        if(!ok)throw new IOException(message);
    }
    public SaveVault(File files,String id)throws IOException{
        check(id.matches("[A-Z]{4}[0-9]{5}"),"Invalid game ID.");
        this.id=id;
        dir=new File(new File(files,"save-vault"),id);
        check(dir.isDirectory()||dir.mkdirs(),"Unable to create backup storage.");
    }
    private static long transfer(InputStream input,OutputStream out,long limit,CRC32 crc)throws IOException{
        long n=0;
        byte[] buf=new byte[32768]; int r;
        while((r=input.read(buf))!=-1){
            n+=r;
            check(n<=limit,"Backup is too large.");
            if(crc!=null)crc.update(buf,0,r);
            if(out!=null)out.write(buf,0,r);
        }
        return n;
    }
    private static void safe(String path)throws IOException{
        check(path.length()>0&&path.length()<600&&!path.startsWith("/")&&!path.contains("\\")&&!path.contains(":")&&path.indexOf(0)<0,"Invalid ZIP path.");
        String[] parts=path.split("/",-1);
        check(parts.length<=32,"Folder tree is too deep.");
        for(int i=0;i<parts.length;i++)check(!parts[i].equals("..")&&!parts[i].equals(".")&&
          (!parts[i].isEmpty()||i==parts.length-1),"Invalid ZIP path.");
    }
    private boolean inspect(File f,File extract)throws IOException{
        check(f.length()>0&&f.length()<=ZIP,"Use a ZIP up to 256 MB.");
        int count=0;long total=0;boolean matched=false, slotInfo=false;
        Set<String> seen=new HashSet<>();
        try(ZipFile zip=new ZipFile(f)){
            check(zip.size()<=MAX_FILES,"Too many files in ZIP.");
            BachataIndex index=BachataIndex.read(zip,id);
            String root=id+"/";
            if(index!=null){
                matched=true;root="saves/";
                if(extract!=null)check(extract.getParentFile().getParentFile().getName().equals(Long.toString(index.user)),"The backup belongs to another local user.");
            }
            Enumeration<? extends ZipEntry> e=zip.entries();
            while(e.hasMoreElements()){
                ZipEntry ent=e.nextElement();
                String name=ent.getName();safe(name);
                check(seen.add(name.toLowerCase(Locale.ROOT)),"Duplicate ZIP entry.");
                Matcher m=TITLE.matcher(name);
                while(m.find()){
                    check(m.group().equalsIgnoreCase(id),"This ZIP mentions "+m.group().toUpperCase(Locale.ROOT)+". Select the matching game.");
                    matched=true;
                }
                if(ent.isDirectory()){check(ent.getSize()==0,"Invalid folder entry.");continue;}
                count++;
                check(ent.getSize()>=0&&ent.getSize()<=RAW-total,"Unpacked saves exceed 512 MB.");
                File target=null;
                boolean manifest=index!=null && name.equals("manifest.json");
                if(extract!=null&&!manifest){
                    check(name.startsWith(root)&&name.split("/").length>=3,"Restore requires a PPSS44 whole-game ZIP.");
                    String path=name.substring(root.length());
                    target=new File(extract,path);
                    check(target.getCanonicalPath().startsWith(extract.getCanonicalPath()+File.separator),"Invalid path.");
                    File parent=target.getParentFile();
                    check((parent.isDirectory()||parent.mkdirs())&&target.createNewFile(),"Couldn’t stage this save.");
                    if(path.matches("[^/]+/sce_sys/param\\.sfo")&&ent.getSize()>0)slotInfo=true;
                }
                CRC32 crc=new CRC32();
                java.security.MessageDigest sha=BachataIndex.digest();
                boolean sfo=name.endsWith("/sce_sys/param.sfo");
                if(sfo)check(ent.getSize()<=1048576,"Metadata is too large.");
                try(InputStream in=new java.security.DigestInputStream(zip.getInputStream(ent),sha);OutputStream out=target==null?null:new FileOutputStream(target)){
                    long n=transfer(in,out,RAW-total,crc);
                    check(n==ent.getSize()&&crc.getValue()==ent.getCrc(),"Corrupted ZIP entry.");
                    total+=n;
                }
                if(index!=null&&!manifest)index.verify(ent,sha.digest());
                if(sfo){
                    try(DataInputStream input=new DataInputStream(zip.getInputStream(ent))){
                        byte[] all=new byte[(int)ent.getSize()];input.readFully(all);
                        check(TitleInfo.parse(all).id.equals(id),"Save metadata belongs to another game.");
                        matched=true;
                    }
                }
            }
            if(index!=null)index.finish();
        }catch(ZipException ex){throw new IOException("Invalid, damaged or encrypted ZIP.");}
        check(count>0&&total>0,"This ZIP contains no data.");
        if(extract!=null)check(matched&&slotInfo,"Expected a matching title and save slot metadata.");
        return matched;
    }
    private File commit(File temp)throws IOException{
        boolean matches=inspect(temp,null);
        File target=new File(dir,System.currentTimeMillis()+"-"+(matches?"id":"unknown")+".zip");
        check(!target.exists(),"Try saving again.");
        Files.move(temp.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE);
        return target;
    }
    public File add(InputStream in)throws IOException{
        check(in!=null,"Cannot read the selected file.");
        File temp=File.createTempFile("import-",".part",dir);
        try{
            try(FileOutputStream out=new FileOutputStream(temp)){transfer(in,out,ZIP,null);out.getFD().sync();}
            return commit(temp);
        }finally{temp.delete();}
    }
    public File[] list()throws IOException{
        File[] a=dir.listFiles(new FileFilter(){public boolean accept(File f){
            return f.isFile()&&f.getName().matches("[0-9]{10,16}-(id|unknown)\\.zip");}});
        check(a!=null,"Unable to read backups.");
        Arrays.sort(a,Collections.reverseOrder());
        return a;
    }
    private File find(String name)throws IOException{
        for(File file:list())if(file.getName().equals(name))return file;
        throw new IOException("Backup not found.");
    }
    public void write(String name,OutputStream out)throws IOException{
        check(out!=null,"Unable to write ZIP.");
        File file=find(name);
        inspect(file,null);
        try(InputStream in=new FileInputStream(file)){transfer(in,out,ZIP,null);}
    }
    public void remove(String name)throws IOException{check(find(name).delete(),"Couldn’t remove the local copy.");}

    // The following operations are for the integrated build only.
    private void pack(File source,String prefix,ZipOutputStream zip,long[] stats)throws IOException{
        File[] files=source.listFiles();check(files!=null,"Cannot read the save folder.");
        for(File f:files){
            check(++stats[0]<=MAX_FILES&&!Files.isSymbolicLink(f.toPath()),"Unsupported save folder.");
            String name=prefix+"/"+f.getName(); safe(name);
            if(f.isDirectory()){
                zip.putNextEntry(new ZipEntry(name+"/"));zip.closeEntry();pack(f,name,zip,stats);
            }else{
                check(f.isFile(),"Invalid save entry.");
                zip.putNextEntry(new ZipEntry(name));
                try(InputStream in=new FileInputStream(f)){stats[1]+=transfer(in,zip,RAW-stats[1],null);}
                zip.closeEntry();
            }
        }
    }
    private void checkLive(File live)throws IOException{
        check(live.getName().equals(id)&&live.isDirectory()&&live.getCanonicalFile().equals(live.getAbsoluteFile()),"Select an existing save for this game.");
    }
    public File capture(File live)throws IOException{
        checkLive(live);
        File temp=File.createTempFile("capture-",".part",dir);
        try{
            try(ZipOutputStream zip=new ZipOutputStream(new BufferedOutputStream(new FileOutputStream(temp)))){
                pack(live,id,zip,new long[2]);
            }
            return commit(temp);
        }finally{temp.delete();}
    }
    private static void purge(File d){
        if(d.isDirectory()&&!Files.isSymbolicLink(d.toPath())){
            File[] files=d.listFiles();if(files!=null)for(File f:files)purge(f);
        }
        d.delete();
    }
    private static void move(File src,File dst)throws IOException{
        Files.move(src.toPath(),dst.toPath(),StandardCopyOption.ATOMIC_MOVE);
    }
    public void restore(String name,File live)throws IOException{
        checkLive(live);
        File old=new File(live.getParentFile(),".prev-"+id);
        check(!old.exists(),"A recovery copy is still present. Reopen the app.");
        File stage=Files.createTempDirectory(live.getParentFile().toPath(),".new-"+id+"-").toFile();
        try{
            inspect(find(name),stage);
            capture(live);
            move(live,old);
            try {move(stage,live);}
            catch(IOException ex){move(old,live);throw ex;}
            purge(old);
        }finally{purge(stage);}
    }
    public static void recover(File parent,String id)throws IOException{
        check(id.matches("[A-Z]{4}[0-9]{5}"),"Bad recovery target.");
        File old=new File(parent,".prev-"+id),live=new File(parent,id);
        if(!old.exists())return;
        if(!live.exists())move(old,live);
        else if(live.isDirectory())purge(old);
    }
}
