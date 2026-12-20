package local.jarvis.samsung;
import android.app.*;
import android.os.*;
import android.content.*;
import android.widget.*;
import android.graphics.Color;
public class Main extends Activity {
 public void onCreate(Bundle b){
  super.onCreate(b);
  LinearLayout layout=new LinearLayout(this);
  layout.setOrientation(LinearLayout.VERTICAL);
  layout.setBackgroundColor(Color.rgb(17,30,44));layout.setPadding(54,130,54,30);
  TextView info=new TextView(this);
  info.setTextColor(Color.WHITE);info.setTextSize(20);
  info.setText("Джарвис дома\n\nСкажи «Джарвис» и дождись сигнала. Затем задай вопрос.\n\nСлово активации распознаётся на телефоне. После сигнала до 15 секунд речи отправляются в домашний Docker. Таймеры и управление ТВ работают локально. Для общих вопросов и подбора фильмов текст получает Z.AI. Когда ТВ выключен, ответ звучит здесь. Остановка микрофона также останавливает сигналы на телефоне.\n");
  layout.addView(info);
  TextView state=new TextView(this);state.setTextColor(Color.CYAN);state.setTextSize(18);layout.addView(state);
  state.post(new Runnable(){public void run(){if(isDestroyed())return;state.setText(Listen.status);state.postDelayed(this,300);}});
  Button start=new Button(this),stop=new Button(this);
  start.setText("Включить микрофон");stop.setText("Остановить");
  layout.addView(start);layout.addView(stop);
  Button city=new Button(this);city.setText("Город для погоды");layout.addView(city);
  ScrollView scroll=new ScrollView(this);scroll.addView(layout);setContentView(scroll);
  new City(this,city);
  start.setOnClickListener(v->launch());
  stop.setOnClickListener(v->{getSharedPreferences("prefs",0).edit().putBoolean("enabled",false).apply();stopService(new Intent(this,Listen.class));Toast.makeText(this,"Остановлено",0).show();});
 }
 public void onRequestPermissionsResult(int code,String[] p,int[] g){if(code==1&&g.length>0&&g[0]==0)launch();}
 private void launch(){
  if(checkSelfPermission("android.permission.RECORD_AUDIO")!=0){requestPermissions(new String[]{"android.permission.RECORD_AUDIO"},1);return;}
  getSharedPreferences("prefs",0).edit().putBoolean("enabled",true).apply();
  startForegroundService(new Intent(this,Listen.class));
 }
}
