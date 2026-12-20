package local.jarvis.nightclock;
import android.app.Activity;
import android.graphics.*;
import android.os.Bundle;
import android.view.*;
import java.util.*;
import java.text.SimpleDateFormat;
public class Clock extends Activity {
 public void onCreate(Bundle b){
  super.onCreate(b);
  getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
  WindowManager.LayoutParams lp=getWindow().getAttributes();
  lp.screenBrightness=.01f;
  getWindow().setAttributes(lp);
  getWindow().getDecorView().setSystemUiVisibility(5894);
  setContentView(new View(this){
   Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
   SimpleDateFormat time=new SimpleDateFormat("HH:mm",Locale.US);
   SimpleDateFormat day=new SimpleDateFormat("EEEE  ·  d MMMM",new Locale("ru"));
   protected void onDraw(Canvas c){
    c.drawColor(Color.BLACK);
    long now=System.currentTimeMillis();
    float h=getHeight(),x=getWidth()*.5f+((now/60000)%7-3)*h*.014f,y=h*(.55f+((now/420000)%5-2)*.017f);
    p.setTextAlign(Paint.Align.CENTER);p.setTypeface(Typeface.create("sans-serif-light",0));
    p.setTextSize(h*.33f);p.setColor(0xff514639);
    c.drawText(time.format(new Date(now)),x,y,p);
    p.setTextSize(h*.048f);p.setColor(0xff42392f);
    c.drawText(day.format(new Date(now)),x,y+h*.116f,p);
    postInvalidateDelayed(60050-now%60000);
   }
  });
 }
}
