package space.co.ppss44;
import org.json.*;
import java.io.*;
import java.util.*;
import java.util.zip.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** Checks the v1 Save Manager manifest and its inventory before a ZIP enters storage. */
final class BachataIndex {
    private final Map<String,JSONObject> records=new HashMap<>();
    final long user;
    private BachataIndex(byte[] data,String id)throws JSONException,IOException{
        JSONObject manifest=new JSONObject(new String(data,StandardCharsets.UTF_8));
        if(manifest.getInt("formatVersion")!=1)throw new IOException("Unsupported save version.");
        if(!id.equals(manifest.getString("namespace")))throw new IOException("This save belongs to a different game ID.");
        user=manifest.getLong("localUserId");
        JSONArray slots=manifest.getJSONArray("slots");
        Set<String> names=new HashSet<>();
        for(int i=0;i<slots.length();i++){
            JSONObject slot=slots.getJSONObject(i);
            String name=slot.getString("directoryName");
            if(!name.matches("[A-Za-z0-9._-]{1,64}")||name.equals(".")||name.equals("..")||!names.add(name))
                throw new IOException("Invalid slot name.");
            JSONArray files=slot.getJSONArray("files");
            for(int j=0;j<files.length();j++){
                JSONObject record=files.getJSONObject(j);
                if(records.put("saves/"+name+"/"+record.getString("path"),record)!=null)
                    throw new IOException("Duplicate file in save manifest.");
            }
        }
        if(records.isEmpty())throw new IOException("No saves listed.");
    }
    static BachataIndex read(ZipFile zip,String id)throws IOException{
        ZipEntry manifest=zip.getEntry("manifest.json");
        if(manifest==null)return null;
        if(manifest.getSize()<1 || manifest.getSize()>2097152)throw new IOException("Invalid manifest size.");
        try(DataInputStream in=new DataInputStream(zip.getInputStream(manifest))){
            byte[] data=new byte[(int)manifest.getSize()];in.readFully(data);
            if(in.read()!=-1)throw new IOException("Invalid manifest length.");
            return new BachataIndex(data,id);
        }catch(JSONException error){throw new IOException("Invalid Bachata manifest.",error);}
    }
    static MessageDigest digest(){
        try{return MessageDigest.getInstance("SHA-256");}
        catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}
    }
    void verify(ZipEntry entry,byte[] digest)throws IOException{
        JSONObject f=records.remove(entry.getName());
        StringBuilder hex=new StringBuilder(64);
        for(byte b:digest)hex.append(Character.forDigit((b&255)>>4,16)).append(Character.forDigit(b&15,16));
        if(f==null||entry.getSize()!=f.optLong("size",-1)||entry.getCrc()!=f.optLong("crc32",-1)
            ||!hex.toString().equalsIgnoreCase(f.optString("sha256","")))
            throw new IOException("This ZIP doesn’t match its save manifest.");
    }
    void finish()throws IOException{if(!records.isEmpty())throw new IOException("Files are missing from this save.");}
}
