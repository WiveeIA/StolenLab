package ia.wivee.stolenlab;
import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.*;
import android.webkit.*;
import android.widget.FrameLayout;
import org.json.JSONObject;
import java.io.*;
import java.util.Arrays;
import java.nio.charset.StandardCharsets;

/** Offline, single-origin viewer with OS-mediated, user-initiated backup files. */
public final class Lab extends Activity {
    private static final String HOST="local.stolenlab.invalid", ORIGIN="https://"+HOST+"/", BAD="application/octet-stream";
    private static final int SAVE=11, OPEN=12, LIMIT=65536;
    private static final String[] ASSETS={"index.html","style.css","app.js","model.js","logo.svg","site.webmanifest","sw.js"};
    private WebView web; private String pending; private boolean picker,navigating;
    @Override public void onCreate(Bundle state){super.onCreate(state);if(state!=null){pending=state.getString("pending");picker=state.getBoolean("picker");}
        getWindow().setStatusBarColor(Color.rgb(16,28,27));getWindow().setNavigationBarColor(Color.rgb(16,28,27));
        FrameLayout root=new FrameLayout(this);web=new WebView(this);web.setBackgroundColor(Color.rgb(16,28,27));root.addView(web,new FrameLayout.LayoutParams(-1,-1));
        root.setOnApplyWindowInsetsListener((v,in)->{if(android.os.Build.VERSION.SDK_INT>=35){android.graphics.Insets a=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());android.graphics.Insets b=in.getInsets(WindowInsets.Type.ime());root.setPadding(a.left,a.top,a.right,Math.max(a.bottom,b.bottom));return WindowInsets.CONSUMED;}return in;});
        setContentView(root);root.requestApplyInsets();WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);s.setBlockNetworkLoads(true);s.setSupportMultipleWindows(false);
        web.setWebViewClient(new WebViewClient(){@Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}@Override public boolean shouldOverrideUrlLoading(WebView w,String url){return true;}
            @Override public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest req){Uri u=req.getUrl();String path=u.getEncodedPath();
                if(!"GET".equals(req.getMethod())||!"https".equals(u.getScheme())||!HOST.equals(u.getEncodedAuthority())||path==null||!path.startsWith("/"))return missing();
                String file=path.substring(1);if(file.isEmpty())file="index.html";
                if(!Arrays.asList(ASSETS).contains(file))return missing();
                String mime=file.endsWith(".js")?"application/javascript":file.endsWith(".css")?"text/css":file.endsWith(".svg")?"image/svg+xml":file.endsWith(".webmanifest")?"application/manifest+json":"text/html";
                try{return new WebResourceResponse(mime,"UTF-8",getAssets().open(file));}catch(IOException ignored){return missing();}}});
        web.setWebChromeClient(new WebChromeClient());web.addJavascriptInterface(new Files(),"FieldFiles");web.loadUrl(ORIGIN+"index.html");if(android.os.Build.VERSION.SDK_INT>=33)Api33.install(this);}
    private static WebResourceResponse missing(){return new WebResourceResponse(BAD,null,404,"Not found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
    private final class Files{
        @JavascriptInterface public void save(String value){if(value==null||value.getBytes(StandardCharsets.UTF_8).length>LIMIT)return;runOnUiThread(()->{
            if(picker||web==null||!(ORIGIN+"index.html").equals(web.getUrl()))return;pending=value;Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/json").putExtra(Intent.EXTRA_TITLE,"stolenlab-backup.json");pick(i,SAVE);});}
        @JavascriptInterface public void open(){runOnUiThread(()->{if(picker||web==null||!(ORIGIN+"index.html").equals(web.getUrl()))return;pick(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"),OPEN);});}}
    private void pick(Intent intent,int code){try{picker=true;startActivityForResult(intent,code);}catch(RuntimeException e){picker=false;pending=null;js("window.fieldError()");}}
    private void js(String code){if(web!=null&&!isFinishing())web.evaluateJavascript(code,null);}
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putString("pending",pending);b.putBoolean("picker",picker);}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=OPEN&&request!=SAVE)return;picker=false;String out=pending;pending=null;if(result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();if(!"content".equals(uri.getScheme())){js("window.fieldError()");return;}
        new Thread(()->{try{if(request==SAVE){if(out==null)throw new IOException();try(OutputStream os=getContentResolver().openOutputStream(uri,"wt")){if(os==null)throw new IOException();os.write(out.getBytes(StandardCharsets.UTF_8));}}else{String value;try(InputStream is=getContentResolver().openInputStream(uri);ByteArrayOutputStream mem=new ByteArrayOutputStream()){if(is==null)throw new IOException();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1){if(n==0||mem.size()+n>LIMIT)throw new IOException();mem.write(buf,0,n);}value=new String(mem.toByteArray(),StandardCharsets.UTF_8);}String literal=JSONObject.quote(value).replace("\u2028","\\u2028").replace("\u2029","\\u2029");runOnUiThread(()->js("window.fieldImport("+literal+")"));}}catch(Exception e){runOnUiThread(()->js("window.fieldError()"));}},"backup-file").start();}
    private static final class Api33{static void install(Lab a){a.getOnBackInvokedDispatcher().registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT,a::back);}}
    @Override public void onBackPressed(){back();}private void back(){if(web==null||navigating)return;navigating=true;web.evaluateJavascript("typeof window.goBack==='function' && window.goBack()",v->{navigating=false;if(!"true".equals(v)&&!isFinishing())finish();});}
    @Override protected void onPause(){super.onPause();if(web!=null)web.onPause();}
    @Override protected void onResume(){super.onResume();if(web!=null)web.onResume();}
    @Override protected void onDestroy(){if(web!=null){web.removeJavascriptInterface("FieldFiles");web.destroy();web=null;}super.onDestroy();}
}
