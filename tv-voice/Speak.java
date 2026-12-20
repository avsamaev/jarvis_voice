package local.mitv.jarvis;
import android.app.Service;
import android.content.Intent;
import android.media.AudioAttributes;
import android.os.*;
import android.speech.tts.*;
import android.util.*;
import java.util.Locale;
import java.nio.charset.StandardCharsets;

public class Speak extends Service {
 private TextToSpeech tts;
 private final Handler h=new Handler(Looper.getMainLooper());
 private int latest;
 private void finish(int id,String status){
  Log.i("JarvisTV",status);
  h.post(()->stopSelfResult(id));
 }
 public IBinder onBind(Intent intent){return null;}
 public int onStartCommand(Intent intent,int flags,int id){
  latest=id;
  android.app.NotificationManager nm=getSystemService(android.app.NotificationManager.class);
  nm.createNotificationChannel(new android.app.NotificationChannel("speech","Джарвис",android.app.NotificationManager.IMPORTANCE_LOW));
  startForeground(1,new android.app.Notification.Builder(this,"speech").setSmallIcon(android.R.drawable.ic_btn_speak_now).setContentTitle("Джарвис").build());
  if(tts!=null){tts.stop();tts.shutdown();}
  final String text;
  try {
   text=new String(Base64.decode(intent.getStringExtra("b64"),Base64.DEFAULT),StandardCharsets.UTF_8);
   if(text.isEmpty()||text.length()>700)throw new IllegalArgumentException();
  } catch(Exception e){finish(id,"invalid");return START_NOT_STICKY;}
  h.postDelayed(()->{if(latest==id)finish(id,"timeout");},85000);
  tts=new TextToSpeech(this,status->h.post(()->{
   if(latest!=id)return;
   if(status!=TextToSpeech.SUCCESS){finish(id,"no engine");return;}
   int result=tts.setLanguage(new Locale("ru","RU"));
   if(result<0){finish(id,"ru unavailable "+result);return;}
   for(Voice v:tts.getVoices()){
    if(v.getLocale().getLanguage().equals("ru")&&!v.isNetworkConnectionRequired()
      &&!v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED)){
     tts.setVoice(v);break;
    }
   }
   Voice voice=tts.getVoice();
   if(voice==null||voice.isNetworkConnectionRequired()){finish(id,"no local voice");return;}
   Log.i("JarvisTV","voice "+voice.getName());
   tts.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
   tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){
    public void onStart(String s){Log.i("JarvisTV","start");}
    public void onError(String s){finish(id,"error");}
    public void onDone(String s){finish(id,"done");}
   });
   if(tts.speak(text,TextToSpeech.QUEUE_FLUSH,null,"answer")<0)finish(id,"rejected");
  }),"com.google.android.tts");
  return START_NOT_STICKY;
 }
 public void onDestroy(){latest=-1;h.removeCallbacksAndMessages(null);if(tts!=null){tts.stop();tts.shutdown();}super.onDestroy();}
}
