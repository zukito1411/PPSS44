package space.co.ppss44;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;

/** Read only the two text fields needed from user-selected SFO metadata. */
public final class TitleInfo {
    public String id = "", title = "";
    private static String text(byte[] b, int off, int end) throws IOException {
        if (off < 0 || off >= end || end > b.length) throw new IOException("Bad field");
        int n = off;
        while (n < end && b[n] != 0 && n - off < 512) n++;
        return new String(b, off, n-off, StandardCharsets.UTF_8).trim();
    }
    public static TitleInfo parse(byte[] bytes) throws IOException {
        ByteBuffer b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
        if (bytes.length < 20 || b.getInt(0) != 0x46535000) throw new IOException("Expected param.sfo");
        int keys = b.getInt(8), data = b.getInt(12), count = b.getInt(16);
        if (count < 1 || count > 4096 || keys < 20+16*count || data <= keys || data > bytes.length)
            throw new IOException("Invalid SFO");
        TitleInfo info = new TitleInfo();
        for(int i=0;i<count;i++){
            int entry = 20+16*i;
            String key = text(bytes, keys+(b.getShort(entry)&65535),data);
            if(!key.equals("TITLE_ID") && !key.equals("TITLE")) continue;
            int offset = b.getInt(entry+12), length=b.getInt(entry+4);
            if(offset<0 || length<=0 || (long)data+offset+length>bytes.length) throw new IOException("Invalid size");
            String value = text(bytes, data+offset, data+offset+length);
            if(key.equals("TITLE_ID")) info.id=value;
            else info.title=value;
        }
        if(!info.id.matches("[A-Z]{4}[0-9]{5}")) throw new IOException("Missing title ID");
        if(info.title.isEmpty()) info.title=info.id;
        return info;
    }
}
