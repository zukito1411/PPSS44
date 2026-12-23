import space.co.ppss44.TitleInfo;
import java.io.IOException;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
public class SfoTest {
 static ByteBuffer fixture(){
  ByteBuffer b=ByteBuffer.allocate(128).order(ByteOrder.LITTLE_ENDIAN);
  b.putInt(0x46535000).putInt(0x101).putInt(52).putInt(72).putInt(2);
  b.putInt(0).putInt(10).putInt(12).putInt(0);
  b.putInt(9).putInt(12).putInt(12).putInt(12);
  b.put("TITLE_ID\0TITLE\0".getBytes(StandardCharsets.UTF_8));
  b.position(72);b.put("TEST00001\0".getBytes());b.position(84);b.put("Test sample\0".getBytes());
  return b;
 }
 public static void main(String[] args)throws Exception{
  ByteBuffer b=fixture();
  TitleInfo item=TitleInfo.parse(b.array());
  if(!item.id.equals("TEST00001")||!item.title.equals("Test sample"))throw new AssertionError();
  for(int i=0;i<96;i++){
   try {TitleInfo.parse(Arrays.copyOf(b.array(),i));throw new AssertionError("length "+i);}
   catch(IOException expected){}
  }
  b.putInt(32,Integer.MAX_VALUE);
  try{TitleInfo.parse(b.array());throw new AssertionError();}catch(IOException expected){}
  System.out.println("PASS: title, id and 97 malformed or truncated inputs");
 }
}
