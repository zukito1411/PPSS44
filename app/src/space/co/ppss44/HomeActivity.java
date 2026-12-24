package space.co.ppss44;

import android.app.Activity;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.DocumentsContract;
import android.util.Base64;
import android.view.KeyEvent;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.*;
import org.json.JSONObject;

public abstract class HomeActivity extends Activity {
    private static final int FOLDER=10, COVER=13;
    private WebView web;
    private boolean ready;
    protected abstract void internal(String action,String value);
    protected abstract void refreshLibrary();
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(0xff032870);
        WebSettings s=web.getSettings();
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setBlockNetworkLoads(true);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setDomStorageEnabled(true);
        s.setJavaScriptEnabled(true);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,String url){return true;}
            @Override public void onPageFinished(WebView v,String url){
                if("file:///android_asset/index.html".equals(url)){ready=true; status();}
            }
        });
        web.addJavascriptInterface(new Bridge(),"Deck");
        web.addOnLayoutChangeListener((view,left,top,right,bottom,ol,ot,or,ob) -> viewport());
        setContentView(web, new android.view.ViewGroup.LayoutParams(-1, -1));
        web.post(() -> web.loadUrl("file:///android_asset/index.html"));
        web.requestFocus();
    }
    @Override public void onWindowFocusChanged(boolean focus){
        super.onWindowFocusChanged(focus);
        if(focus) getWindow().getDecorView().setSystemUiVisibility(5894);
    }
    @Override protected void onResume(){super.onResume(); if(ready) status();}
    @Override protected void onDestroy(){ready=false; web.destroy(); super.onDestroy();}
    private void viewport(){
        int w=web.getWidth(), h=web.getHeight();
        if(w>0 && h>0) deliver("viewport",Double.toString((double)h/w));
    }
    private void status(){ viewport(); deliver("status","built-in"); refreshLibrary(); }
    protected final void deliver(final String kind, final String data){
        runOnUiThread(new Runnable(){public void run(){
            if(ready) web.evaluateJavascript("window.receive("+JSONObject.quote(kind)+","+JSONObject.quote(data)+")",null);
        }});
    }
    public void onBackPressed(){if(ready) deliver("key","Escape");else finish();}
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        int code=e.getKeyCode();
        String key=null;
        switch(code){
            case 96:case 23:key="Enter";break;
            case 97:key="Escape";break;
            case 102:key="PageUp";break;
            case 103:key="PageDown";break;
            case 108:key="Options";break;
            case 19:key="ArrowUp";break;
            case 20:key="ArrowDown";break;
            case 21:key="ArrowLeft";break;
            case 22:key="ArrowRight";break;
        }
        if(ready && key!=null){
            if(e.getAction()==KeyEvent.ACTION_DOWN && (e.getRepeatCount()==0 || key.startsWith("Arrow"))) deliver("key",key);
            return true;
        }
        return super.dispatchKeyEvent(e);
    }
    public final class Bridge {
        @JavascriptInterface public void send(final String command,final String value){
            if(command==null || value==null || value.length()>120000 || command.length()>32)return;
            runOnUiThread(new Runnable(){public void run(){
                try { doAction(command,value); }
                catch(Exception ex){deliver("error","Android couldn’t complete this step. Check your files and try again.");}
            }});
        }
    }
    private static final int IN_ZIP=21, OUT_ZIP=22;
    private String pendingGame, pendingZip;
    private static final java.util.concurrent.atomic.AtomicBoolean doingZip=new java.util.concurrent.atomic.AtomicBoolean();
    public static final java.util.concurrent.atomic.AtomicBoolean sessionLock=new java.util.concurrent.atomic.AtomicBoolean();

    private void saveCommand(String cmd,JSONObject data)throws Exception{
        String game=data.getString("id"),zip=data.optString("name","");
        if(!game.matches("[A-Z]{4}[0-9]{5}"))return;
        if("zipIn".equals(cmd)||"zipOut".equals(cmd)){
            boolean exporting=cmd.equals("zipOut");
            pendingGame=game;pendingZip=zip;
            Intent picker=new Intent(exporting?"android.intent.action.CREATE_DOCUMENT":"android.intent.action.OPEN_DOCUMENT");
            picker.setType(exporting?"application/zip":"*/*").addCategory(Intent.CATEGORY_OPENABLE);
            if(exporting)picker.putExtra(Intent.EXTRA_TITLE,game+"-"+zip);
            startActivityForResult(picker,exporting?OUT_ZIP:IN_ZIP);return;
        }
        runZip(cmd,game,zip,null);
    }
    private File activeSaves(String id)throws IOException{
        File homeDir=new File(getFilesDir(),"runtime-home/.local/share/shadPS4/home").getCanonicalFile();
        if(!homeDir.toPath().startsWith(getFilesDir().getCanonicalFile().toPath()))throw new IOException("Unsupported save location.");
        File[] users=homeDir.listFiles();File found=null;
        if(users!=null)for(File user:users){
            if(!user.getName().matches("[0-9]+"))continue;
            File parent=new File(user,"savedata");
            if(!parent.getCanonicalFile().equals(parent.getAbsoluteFile()))continue;
            SaveVault.recover(parent,id);
            File saves=new File(parent,id);
            if(!saves.isDirectory())continue;
            if(found!=null)throw new IOException("Multiple save users found. No changes made.");
            found=saves;
        }
        if(found==null)throw new IOException("Make an in-game save first and close the game.");
        return found;
    }
    private void runZip(final String command,final String id,final String name,final Uri uri){
        if(!doingZip.compareAndSet(false,true)){deliver("error","Wait for the current ZIP operation to finish.");return;}
        new Thread(new Runnable(){public void run(){
            boolean held=false;
            try{
                SaveVault vault=new SaveVault(getFilesDir(),id);
                String message="";
                if(command.equals("zipIn")){
                    try(InputStream in=getContentResolver().openInputStream(uri)){
                        File copy=vault.add(in);
                        message=copy.getName().endsWith("-unknown.zip")?"Copy stored. No game ID found in ZIP paths. Check the edition.":"Backup stored. Live saves are unchanged.";
                    }
                }else if(command.equals("zipOut")){
                    try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){vault.write(name,out);}
                    message="ZIP exported. Keep a copy outside PPSS44.";
                }else if(command.equals("zipRemove")){
                    vault.remove(name);message="Local backup removed.";
                }else if(command.equals("zipSnapshot")||command.equals("zipRestore")){
                    held=sessionLock.compareAndSet(false,true);
                    if(!held)throw new IOException("Stop the game first.");
                    File live=activeSaves(id);
                    if(command.equals("zipSnapshot")){vault.capture(live);message="Save copied. Choose the new backup to export.";}
                    else{vault.restore(name,live);message="Restored. Your previous saves were backed up first.";}
                }
                org.json.JSONArray backups=new org.json.JSONArray();
                for(File f:vault.list())backups.put(new JSONObject().put("name",f.getName()).put("bytes",f.length()));
                deliver("backups",new JSONObject().put("id",id).put("items",backups).put("message",message).toString());
            }catch(IOException ex){
                String reason=ex.getMessage();
                deliver("error",reason!=null&&reason.length()<100&&!reason.contains("/")?reason:"File operation failed. Check the ZIP and available storage.");
            }catch(Exception ex){deliver("error","Unable to process this ZIP. Check the file and try again.");}
            finally{if(held)sessionLock.set(false);doingZip.set(false);}
        }}).start();
    }


    private void doAction(String command,String value) throws Exception {
        if(command.startsWith("zip")){saveCommand(command,new JSONObject(value));return;}
        if("exit".equals(command)){finish();return;}
        if("website".equals(command)){
            startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://github.com/zukito1411/PPSS44")));return;
        }
        if("library".equals(command)||"play".equals(command)||"drivers".equals(command)||"advanced".equals(command)||"link".equals(command)||"unlink".equals(command)){
            JSONObject data=new JSONObject(value);
            String id=data.optString("id","");
            if((command.equals("play") || command.equals("unlink") || !id.isEmpty()) && !id.matches("[A-Z]{4}[0-9]{5}"))return;
            internal(command,id);return;
        }
        if("apply".equals(command)||"power".equals(command)){internal(command,value);return;}
        if("folder".equals(command)){startActivityForResult(new Intent("android.intent.action.OPEN_DOCUMENT_TREE"),FOLDER);return;}
        if("cover".equals(command)){
            startActivityForResult(new Intent("android.intent.action.OPEN_DOCUMENT").addCategory(Intent.CATEGORY_OPENABLE)
                .setType("image/*"),COVER);
        }
    }
    private byte[] read(Uri u,int max) throws IOException{
        if(u==null || !"content".equals(u.getScheme()))throw new IOException();
        try(InputStream input=getContentResolver().openInputStream(u); ByteArrayOutputStream out=new ByteArrayOutputStream()){
            if(input==null)throw new IOException();
            byte[] b=new byte[8192];int n;
            while((n=input.read(b))!=-1){
                if(n+out.size()>max)throw new IOException();
                out.write(b,0,n);
            }
            return out.toByteArray();
        }
    }
    private String child(Uri tree,String id,String name) throws IOException{
        Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,id);
        Cursor c=getContentResolver().query(children,new String[]{"document_id","_display_name"},null,null,null);
        if(c==null)throw new IOException();
        try{while(c.moveToNext())if(name.equalsIgnoreCase(c.getString(1)))return c.getString(0);}finally{c.close();}
        return null;
    }
    private void folder(Uri tree)throws Exception{
        String root=DocumentsContract.getTreeDocumentId(tree);
        String dir=child(tree,root,"sce_sys"); if(dir==null)dir=root;
        String sfo=child(tree,dir,"param.sfo");
        if(sfo==null)throw new IOException();
        TitleInfo game=TitleInfo.parse(read(DocumentsContract.buildDocumentUriUsingTree(tree,sfo),1048576));
        JSONObject data=new JSONObject().put("id",game.id).put("title",game.title);
        try{
            String icon=child(tree,dir,"icon0.png");
            if(icon!=null)data.put("art",Base64.encodeToString(read(DocumentsContract.buildDocumentUriUsingTree(tree,icon),3145728),2));
        }catch(Exception ignored){}
        deliver("game",data.toString());
    }
    @Override protected void onActivityResult(final int req,int result,Intent data){
        super.onActivityResult(req,result,data);
        if(req!=FOLDER && req!=COVER && req!=IN_ZIP && req!=OUT_ZIP)return;
        final String game=pendingGame,zip=pendingZip;
        pendingGame=null;pendingZip=null;
        if(result!=RESULT_OK || data==null || data.getData()==null)return;
        final Uri uri=data.getData();
        if(!"content".equals(uri.getScheme()))return;
        if(req==IN_ZIP||req==OUT_ZIP){
            if(game==null){deliver("error","Open Save Data and try again.");return;}
            runZip(req==IN_ZIP?"zipIn":"zipOut",game,zip,uri);
            return;
        }
        new Thread(new Runnable(){public void run(){
            try{
                if(req==FOLDER)folder(uri);
                if(req==COVER)deliver("cover",Base64.encodeToString(read(uri,4194304),2));
            }catch(Exception ex){
                deliver("error",req==FOLDER?"Choose a game folder with sce_sys/param.sfo, or enter its game ID.":
                    req==COVER?"Choose a PNG or JPEG smaller than 4 MB.":"Couldn’t read or save the settings file. Try again.");
            }
        }}).start();
    }
}
