package io.homeassistant.companion.android.microwakeword;
import java.nio.*;
import java.io.*;
import android.content.Context;
public class MicroWakeWord {
 static {System.loadLibrary("microwakeword");}
 private static native long nativeCreate(ByteBuffer b,int sr,int step,float cutoff,int window);
 private static native boolean nativeProcessAudio(long h,short[] data);
 private static native void nativeReset(long h);
 private static native void nativeDestroy(long h);
 private final ByteBuffer buffer;
 private final long h;
 public MicroWakeWord(Context ctx,float threshold) throws IOException{
  try(InputStream s=ctx.getAssets().open("jarvis.tflite")){
   buffer=ByteBuffer.allocateDirect(s.available()).order(ByteOrder.nativeOrder());
   byte[] b=new byte[4096];int n;
   while((n=s.read(b))>0)buffer.put(b,0,n);
   buffer.rewind();
  }
  h=nativeCreate(buffer,16000,10,threshold,5);
  if(h==0) throw new IOException("model");
 }
 public boolean push(short[] x){return nativeProcessAudio(h,x);}
 public void reset(){nativeReset(h);}
 public void close(){nativeDestroy(h);}
}
