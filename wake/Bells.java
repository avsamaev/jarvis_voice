package local.jarvis.samsung;
import android.app.*;
import android.content.*;
import android.media.*;
import android.speech.tts.*;
import android.os.*;
import android.util.Log;
import org.json.*;
import java.util.*;

class Bells {
 private final Listen owner;
 final Reply reply;
 private final Handler h=new Handler(Looper.getMainLooper());
 private final SharedPreferences prefs;
 private final NotificationManager nm;
 private Ringtone ringtone;
 private TextToSpeech tts;
 private boolean spoken=false;
 private void narrate(String message,String id,boolean google){
  if(!id.equals(current)||message.isEmpty())return;
  if(tts!=null)tts.shutdown();
  tts=new TextToSpeech(owner,code->h.post(()->{
   if(!id.equals(current)||tts==null)return;
   if(code==TextToSpeech.SUCCESS && tts.getVoices()!=null){
    for(Voice v:tts.getVoices()){
     if(!v.getLocale().getLanguage().equals("ru")||v.isNetworkConnectionRequired()||
        v.getFeatures().contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED))continue;
     if(tts.setVoice(v)!=TextToSpeech.SUCCESS)continue;
     tts.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build());
     tts.setOnUtteranceProgressListener(new UtteranceProgressListener(){
      public void onStart(String s){Log.i(Listen.TAG,"alarm speech start");}
      public void onError(String s){finish("error");}
      public void onDone(String s){finish("done");}
      private void finish(String status){h.post(()->{Log.i(Listen.TAG,"alarm speech "+status);if(id.equals(current)&&ringtone!=null)ringtone.setVolume(.55f);});}
     });
     if(ringtone!=null)ringtone.setVolume(.08f);
     if(tts.speak(message,TextToSpeech.QUEUE_FLUSH,null,id)==TextToSpeech.SUCCESS)return;
    }
   }
   if(!google)narrate(message,id,true);
   else Log.w(Listen.TAG,"no local Russian speech");
  }),google?"com.google.android.tts":"com.samsung.SMT");
 }
 private String current="",muted="";
 private JSONArray jobs=new JSONArray();
 private final Runnable tick=new Runnable(){
  public void run(){
   if(!owner.running)return;
   long now=System.currentTimeMillis()/1000;
   JSONObject next=null;
   for(int i=0;i<jobs.length();i++){
    JSONObject j=jobs.optJSONObject(i);
    long at=j.optLong("at");
    if(now>=at && now<j.optLong("ring",at+(j.optString("kind").equals("alarm")?120:45))
       && !j.optString("id").equals(muted)){next=j;break;}
   }
   if(next==null){if(!current.isEmpty())stop();}
   else if(!current.equals(next.optString("id")))start(next);
   if(next!=null&&!spoken&&!next.optString("text").isEmpty()&&
         (next.optBoolean("phone")||(!next.has("phone") && now-next.optLong("at")>=6))){
    spoken=true;narrate(next.optString("text"),current,false);
   }
   h.postDelayed(this,500);
  }
 };
 Bells(Listen service){
  owner=service;reply=new Reply(service);
  prefs=owner.getSharedPreferences("clock",0);
  nm=owner.getSystemService(NotificationManager.class);
  nm.createNotificationChannel(new NotificationChannel("clock","Таймеры и будильники",2));
  try{jobs=new JSONArray(prefs.getString("jobs","[]"));}catch(Exception ignored){}
  muted=prefs.getString("muted","");
  h.post(tick);
 }
 void update(byte[] data)throws Exception{
  String json=new String(data,"UTF-8");
  JSONObject packet=json.startsWith("{")?new JSONObject(json):null;
  JSONArray list=packet==null?new JSONArray(json):packet.getJSONArray("jobs");
  if(packet!=null)h.post(()->{if(owner.running)reply.accept(packet.optJSONObject("say"));});
  h.post(()->{if(owner.running){jobs=list;prefs.edit().putString("jobs",list.toString()).apply();}});
 }
 private void start(JSONObject obj){
  stop();
  current=obj.optString("id");
  Intent dismiss=new Intent(owner,Listen.class).setAction("dismiss").putExtra("alarm",current);
  PendingIntent action=PendingIntent.getService(owner,3,dismiss,PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
  nm.notify(4,new Notification.Builder(owner,"clock").setSmallIcon(android.R.drawable.ic_lock_idle_alarm)
   .setContentTitle("Джарвис • Сигнал").setContentText(obj.optString("text")).setVisibility(Notification.VISIBILITY_PRIVATE)
   .setOngoing(true).addAction(new Notification.Action.Builder(null,"Выключить",action).build()).build());
  try{
   ringtone=RingtoneManager.getRingtone(owner,RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM));
   ringtone.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build());
   ringtone.setLooping(true);ringtone.setVolume(.55f);ringtone.play();
   Log.i(Listen.TAG,"alarm started playing="+ringtone.isPlaying());
  }catch(Exception e){Log.e(Listen.TAG,"alarm sound unavailable",e);}
 }
 void dismiss(String id){
  if(current.isEmpty()||!current.equals(id))return;
  muted=current;prefs.edit().putString("muted",muted).apply();
  stop();
  new Thread(()->{try{owner.send(("X"+id).getBytes("UTF-8"));}catch(Exception ignored){}}).start();
 }
 void stop(){
  spoken=false;if(tts!=null){tts.stop();tts.shutdown();tts=null;}
  if(ringtone!=null)ringtone.stop();
  if(!current.isEmpty())Log.i(Listen.TAG,"alarm stopped");
  current="";nm.cancel(4);
 }
 void close(){reply.close();h.removeCallbacksAndMessages(null);stop();}
}
