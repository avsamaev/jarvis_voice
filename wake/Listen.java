package local.jarvis.samsung;
import android.app.*;
import android.content.*;
import android.media.*;
import android.os.*;
import android.util.Log;
import io.homeassistant.companion.android.microwakeword.MicroWakeWord;
import java.io.*;
import java.nio.*;
import java.util.Arrays;

public class Listen extends Service {
 static final float CUTOFF=.11f;
 static void boost(short[] samples){
  for(int i=0;i<samples.length;i++){
   int v=samples[i],a=Math.abs(v);
   int out=a<=10000 ? 2*a : 20000+(a-10000)*12767/22768;
   samples[i]=(short)(v<0?-out:out);
  }
 }
 static final String TAG="JarvisWake";
 volatile boolean running;
 public IBinder onBind(Intent i){return null;}
 Bells bells;
 byte[] revision=new byte[16];
 static volatile String status="Микрофон выключен";
 public int onStartCommand(Intent i,int flags,int id){
  NotificationManager nm=getSystemService(NotificationManager.class);
  nm.createNotificationChannel(new NotificationChannel("listen","Микрофон",2));
  PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,Main.class),PendingIntent.FLAG_IMMUTABLE);
  startForeground(1,new Notification.Builder(this,"listen").setSmallIcon(android.R.drawable.ic_btn_speak_now)
    .setContentTitle("Джарвис дома").setContentText("Микрофон включён. Нажми для управления").setContentIntent(open).setOngoing(true).build());
  if(!running){running=true;bells=new Bells(this);new Thread(this::listen).start();}
  if(i!=null && "dismiss".equals(i.getAction()))bells.dismiss(i.getStringExtra("alarm"));
  return START_STICKY;
 }
 public void onDestroy(){running=false;if(bells!=null)bells.close();status="Микрофон выключен";super.onDestroy();}
 byte[] key;
 int send(byte[] audio)throws Exception{
  byte[][] reply=new byte[1][];
  int code=exchange(audio,key,reply);
  if(reply[0]!=null){
    byte[] json=reply[0];
    byte[] hash=Arrays.copyOf(java.security.MessageDigest.getInstance("SHA-256").digest(json),16);
    if(!Arrays.equals(revision,hash)){bells.update(json);revision=hash;Log.i(TAG,"schedule synced");}
  }
  return code;
 }
 static int exchange(byte[] audio,byte[] key,byte[][] reply)throws Exception{
  boolean geo=audio.length<504 && audio[0]=='G';
  byte[] nonce=new byte[12];new java.security.SecureRandom().nextBytes(nonce);
  javax.crypto.Cipher cipher=javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");
  cipher.init(1,new javax.crypto.spec.SecretKeySpec(key,"AES"),new javax.crypto.spec.GCMParameterSpec(128,nonce));
  byte[] data=cipher.doFinal(ByteBuffer.allocate(audio.length+8).putLong(System.currentTimeMillis()/1000).put(audio).array());
  java.net.HttpURLConnection c=(java.net.HttpURLConnection)new java.net.URL(Endpoint.URL).openConnection();
  try{
   c.setConnectTimeout(4000);c.setReadTimeout(geo?12000:audio.length==1?3000:70000);c.setInstanceFollowRedirects(false);
   c.setRequestMethod("POST");c.setDoOutput(true);c.setFixedLengthStreamingMode(12+data.length);
   c.setRequestProperty("Content-Type","application/octet-stream");
   try(OutputStream o=c.getOutputStream()){o.write(nonce);o.write(data);}
   int code=c.getResponseCode();
   if(geo||(audio.length==17 && audio[0]=='S')){
    int n=c.getContentLength();
    if(code!=200||n<30||n>65536)throw new IOException("schedule unavailable");
    byte[] packet=new byte[n];
    try(DataInputStream src=new DataInputStream(c.getInputStream())){src.readFully(packet);}
    cipher.init(2,new javax.crypto.spec.SecretKeySpec(key,"AES"),new javax.crypto.spec.GCMParameterSpec(128,packet,0,12));
    cipher.updateAAD((geo?"geo":"schedule").getBytes("UTF-8"));cipher.updateAAD(nonce);
    byte[] json=cipher.doFinal(packet,12,n-12);
    reply[0]=json;
   }
   return code;
  }finally{c.disconnect();}
 }
 double read(AudioRecord r,short[] x)throws IOException{
  if(r.read(x,0,x.length)!=x.length)throw new IOException("mic");
  double sum=0;for(short v:x)sum+=v*v;boost(x);return Math.sqrt(sum/x.length);
 }
 void signal(char command){
  try{Log.i(TAG,"volume "+command+" "+send(new byte[]{(byte)command}));}
  catch(Exception e){Log.w(TAG,"volume unavailable");}
 }
 void listen(){
  AudioRecord r=null;MicroWakeWord model=null;ToneGenerator tone=null;
  try{
   key=android.util.Base64.decode(java.nio.file.Files.readAllBytes(new File(getFilesDir(),"pair").toPath()),0);
   if(key.length!=32)throw new IOException("pair");
   new Thread(()->{
    while(running){
     try{send(ByteBuffer.allocate(17).put((byte)'S').put(revision).array());}
     catch(Exception e){SystemClock.sleep(4000);}
    }
   }).start();
   model=new MicroWakeWord(this,CUTOFF);
   tone=new ToneGenerator(AudioManager.STREAM_MUSIC,45);
   r=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,16,2,Math.max(16000,AudioRecord.getMinBufferSize(16000,16,2)*2));
   short[] x=new short[160];
   while(running){
    r.startRecording();model.reset();for(int z=0;z<300;z++)model.push(new short[160]);
    status="Микрофон включён • Жду «Джарвис»";Log.i(TAG,"listening");
    double noise=80;
    while(running){
     double level=read(r,x);
     if(model.push(x))break;
     noise+=.012*(Math.min(level,noise*2)-noise);
    }
    if(!running)break;
    Log.i(TAG,"wake");bells.reply.interrupt();Thread duck=new Thread(()->signal('D'));duck.start();status="Говори";tone.startTone(ToneGenerator.TONE_PROP_BEEP,80);
    for(int i=0;i<8;i++)read(r,x);
    ByteBuffer b=ByteBuffer.allocate(480000).order(ByteOrder.LITTLE_ENDIAN);
    int voiced=0,quiet=0;
    for(int i=0;i<1500&&running;i++){
     double level=read(r,x);
     for(short v:x)b.putShort(v);
     if(level>Math.max(45,noise*2.2)){voiced++;quiet=0;}else quiet++;
     if(voiced>=12&&quiet>85||voiced<12&&i>450)break;
    }
    r.stop();
    if(!running)break;
    duck.join(1500);
    if(voiced<12){signal('R');Log.i(TAG,"silence");continue;}
    int cooldown=30;
    status="Обрабатываю вопрос";
    try{
     int code=send(Arrays.copyOf(b.array(),b.position()));
     if(code==202)cooldown=3;
     Log.i(TAG,"response "+code);status=code==202?"Команда отправлена":code==204?"Запрос выполнен":"Ошибка сервера "+code;
    }catch(Exception e){Log.e(TAG,"send",e);status="Нет связи с сервером";}
    for(int i=0;i<cooldown&&running;i++)Thread.sleep(100);
   }
  }catch(Exception e){Log.e(TAG,"listen",e);stopSelf();}
  finally{if(r!=null)r.release();if(model!=null)model.close();if(tone!=null)tone.release();}
 }
}
