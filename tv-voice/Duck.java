package local.mitv.jarvis;
import android.app.*;
import android.content.Intent;
import android.media.AudioManager;
import android.os.*;
import android.util.Log;

public class Duck extends Service {
 private final Handler h=new Handler(Looper.getMainLooper());
 private AudioManager audio;
 private int before=-1,low=-1;
 private final Runnable timeout=()->{restore();stopSelf();};
 public IBinder onBind(Intent intent){return null;}
 private void restore(){
  h.removeCallbacks(timeout);
  if(before>=0 && audio.getStreamVolume(3)==low && !audio.isStreamMute(3))
   audio.setStreamVolume(3,before,0);
  before=-1;
  Log.i("JarvisDuck","restore "+audio.getStreamVolume(3));
 }
 public int onStartCommand(Intent intent,int flags,int id){
  audio=getSystemService(AudioManager.class);
  NotificationManager nm=getSystemService(NotificationManager.class);
  nm.createNotificationChannel(new NotificationChannel("duck","Громкость",2));
  startForeground(2,new Notification.Builder(this,"duck").setSmallIcon(android.R.drawable.ic_btn_speak_now).setContentTitle("Джарвис слушает").build());
  if(intent!=null && intent.getBooleanExtra("lower",false)){
   int v=audio.getStreamVolume(3);
   if(before<0 && v>1 && !audio.isStreamMute(3)){
    before=v;low=(v+1)/2;audio.setStreamVolume(3,low,0);
    Log.i("JarvisDuck","lower "+v+" to "+low);
   }
   h.removeCallbacks(timeout);h.postDelayed(timeout,18000);
  }else{restore();stopSelf();}
  return START_NOT_STICKY;
 }
 public void onDestroy(){if(before>=0)restore();super.onDestroy();}
}
