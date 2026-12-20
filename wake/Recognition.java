package local.jarvis.samsung;
import android.content.Intent;
import android.speech.*;
public class Recognition extends RecognitionService {
 protected void onStartListening(Intent i,Callback callback){
  try{callback.error(SpeechRecognizer.ERROR_CLIENT);}catch(android.os.RemoteException ignored){}
 }
 protected void onCancel(Callback callback){}
 protected void onStopListening(Callback callback){}
}
