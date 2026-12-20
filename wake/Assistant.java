package local.jarvis.samsung;
import android.content.Intent;
import android.service.voice.VoiceInteractionService;
import android.util.Log;
public class Assistant extends VoiceInteractionService {
 public void onReady(){
  super.onReady();
  boolean enabled=getSharedPreferences("prefs",0).getBoolean("enabled",true);
  Log.i(Listen.TAG,"assistant ready enabled="+enabled);
  if(enabled && checkSelfPermission("android.permission.RECORD_AUDIO")==0){
   try{startForegroundService(new Intent(this,Listen.class));}
   catch(RuntimeException e){Log.e(Listen.TAG,"autostart",e);}
  }
 }
}
