package local.jarvis.samsung;
import android.service.voice.*;
import android.content.Intent;
import android.os.Bundle;
public class Session extends VoiceInteractionSessionService {
 public VoiceInteractionSession onNewSession(Bundle args){
  return new VoiceInteractionSession(this){
   public void onShow(Bundle args,int flags){
    super.onShow(args,flags);
    try{startAssistantActivity(new Intent(Intent.ACTION_ASSIST).setPackage("io.homeassistant.companion.android"));}
    catch(RuntimeException e){startAssistantActivity(new Intent(Session.this,Main.class));}
    finally{finish();}
   }
  };
 }
}
