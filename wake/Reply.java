package local.jarvis.samsung;

import android.media.AudioAttributes;
import android.os.*;
import android.speech.tts.*;
import android.util.Log;
import org.json.JSONObject;

class Reply {
 private final Listen owner;
 private final Handler h=new Handler(Looper.getMainLooper());
 private TextToSpeech tts;
 private String last="";
 private String pending;
 private boolean ready;
 Reply(Listen owner){this.owner=owner;}
 void accept(JSONObject msg){
  if(msg==null || msg.optLong("until")<System.currentTimeMillis()/1000 || last.equals(msg.optString("id")))return;
  last=msg.optString("id");
  pending=msg.optString("text");
  if(ready)say();
  else if(tts==null)init(false);
 }
 private void init(boolean google){
  tts=new TextToSpeech(owner,code->h.post(()->{
   if(!owner.running||tts==null)return;
   if(code==TextToSpeech.SUCCESS && tts.getVoices()!=null){
    for(Voice v:tts.getVoices()){
     if(!v.getLocale().getLanguage().equals("ru")||v.isNetworkConnectionRequired()||
        v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))continue;
     if(tts.setVoice(v)!=TextToSpeech.SUCCESS)continue;
     tts.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
     tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){
      public void onStart(String s){Log.i(Listen.TAG,"phone reply start");}
      public void onDone(String s){Log.i(Listen.TAG,"phone reply done");}
      public void onError(String s){Log.w(Listen.TAG,"phone reply error");}
     });
     ready=true;say();return;
    }
   }
   tts.shutdown();tts=null;
   if(!google)init(true);else Log.w(Listen.TAG,"no local Russian voice");
  }),google?"com.google.android.tts":"com.samsung.SMT");
 }
 private void say(){tts.speak(pending,TextToSpeech.QUEUE_FLUSH,null,last);pending=null;}
 void interrupt(){h.post(()->{if(ready)tts.stop();});}
 void close(){ready=false;if(tts!=null){tts.shutdown();tts=null;}}
}
